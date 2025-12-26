"""
Factory_Spec_Converter.py
=========================
Factory Spec 変換ツールの Streamlit UI
Mizuno / Mikihouse フォーマットに対応

UI/UXガイドライン準拠:
- Hickの法則: パス設定は詳細設定に隠蔽（初心者保護）
- Fittsの法則: 変換ボタンをファイル選択直下に配置
- 逐次開示: 詳細設定は折りたたみ
- フィードバック: 処理状態を明確に表示
- 一貫性: 部位名管理ページとスタイル統一
"""

import sys
from pathlib import Path

import streamlit as st


def get_japanese_error_message(error: Exception) -> str:
    """
    エラーを日本語のユーザーフレンドリーなメッセージに変換する。

    Args:
        error: 発生した例外

    Returns:
        日本語のエラーメッセージ
    """
    error_str = str(error).lower()
    error_type = type(error).__name__

    # ファイル関連エラー
    if isinstance(error, FileNotFoundError):
        return "ファイルが見つかりません。ファイルパスを確認してください。"
    if isinstance(error, PermissionError):
        return "ファイルへのアクセス権限がありません。ファイルが開いている場合は閉じてください。"
    if "no such file" in error_str:
        return "指定されたファイルが存在しません。"

    # Excel関連エラー
    if "openpyxl" in error_str or "xlsx" in error_str:
        if "corrupt" in error_str or "invalid" in error_str:
            return "Excelファイルが破損しているか、形式が正しくありません。"
        if "sheet" in error_str:
            return "Excelファイルに必要なシートが見つかりません。"
        return "Excelファイルの読み込みに失敗しました。ファイル形式を確認してください。"

    # JSON関連エラー
    if "json" in error_str or isinstance(error, (ValueError,)) and "json" in error_type.lower():
        return "設定ファイル（JSON）の形式が正しくありません。JSONの構文を確認してください。"

    # 部品・変換関連エラー
    if "part" in error_str or "部品" in error_str:
        return "部品情報の処理中にエラーが発生しました。入力ファイルの形式を確認してください。"
    if "mapping" in error_str or "マッピング" in error_str:
        return "マッピング処理中にエラーが発生しました。設定ファイルを確認してください。"

    # テンプレート関連エラー
    if "template" in error_str or "テンプレート" in error_str:
        return "テンプレートファイルの読み込みに失敗しました。テンプレートが存在するか確認してください。"

    # ネットワーク関連エラー（LLM使用時）
    if "connection" in error_str or "timeout" in error_str or "network" in error_str:
        return "ネットワーク接続エラーが発生しました。LLM設定を確認してください。"

    # メモリ関連エラー
    if isinstance(error, MemoryError):
        return "メモリ不足エラーが発生しました。ファイルサイズが大きすぎる可能性があります。"

    # キー・属性関連エラー
    if isinstance(error, KeyError):
        return f"必要なデータが見つかりません: {error}"
    if isinstance(error, AttributeError):
        return "データ構造が想定と異なります。入力ファイルの形式を確認してください。"

    # その他のエラー
    return "予期しないエラーが発生しました。詳細情報を確認してください。"

# srcディレクトリをパスに追加
src_dir = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_dir))

from parse_factory_spec import parse_factory_spec, factory_spec_to_dict
from generate_workbook import WorkbookGenerator, GenerationConfig
from generate_workbook_mikihouse import (
    MikihouseWorkbookGenerator,
    MikihouseInputParser,
    MikihouseGenerationConfig
)

# 対応フォーマット
OUTPUT_FORMATS = ["Mizuno", "Mikihouse"]


def init_session_state():
    """セッション状態を初期化"""
    if "conversion_result" not in st.session_state:
        st.session_state.conversion_result = None
    if "unknown_parts" not in st.session_state:
        st.session_state.unknown_parts = []
    if "parsed_spec" not in st.session_state:
        st.session_state.parsed_spec = None
    if "metadata_values" not in st.session_state:
        st.session_state.metadata_values = None
    if "spec_parsed" not in st.session_state:
        st.session_state.spec_parsed = False
    if "factory_spec_obj" not in st.session_state:
        st.session_state.factory_spec_obj = None
    if "last_uploaded_file" not in st.session_state:
        st.session_state.last_uploaded_file = None
    if "output_format" not in st.session_state:
        st.session_state.output_format = "Mizuno"
    if "mikihouse_identifier" not in st.session_state:
        st.session_state.mikihouse_identifier = ""
    if "temp_file_path" not in st.session_state:
        st.session_state.temp_file_path = None


def clear_parse_state():
    """パース状態をクリア（新しいファイルがアップロードされた時）"""
    st.session_state.conversion_result = None
    st.session_state.unknown_parts = []
    st.session_state.parsed_spec = None
    st.session_state.metadata_values = None
    st.session_state.spec_parsed = False
    st.session_state.factory_spec_obj = None
    # 前回のテンポラリファイルを削除
    if st.session_state.temp_file_path and Path(st.session_state.temp_file_path).exists():
        try:
            Path(st.session_state.temp_file_path).unlink()
        except Exception:
            pass
    st.session_state.temp_file_path = None


def get_default_metadata(spec=None) -> dict:
    """デフォルトのメタデータ値を取得"""
    import re

    # Specから値を取得（存在する場合）
    sample_size = ""
    size_range = ""
    customer = "MIZUNO"
    last_no = ""
    sample_no = ""

    if spec:
        # factory_spec_to_dict は metadata キーの下にデータを格納
        metadata = spec.get("metadata", spec)  # metadataキーがなければspec自体を使用

        # SAMPLE SIZE と SIZE RANGE のパース
        # 例: "#27.0（22.0-28.0）" or "#27.0(22.0-28.0)" -> sample_size="27.0", size_range="22.0-28.0"
        raw_size = metadata.get("sample_size", "")
        if raw_size:
            # 全角括弧（）と半角括弧()の両方に対応
            # 括弧内のSIZE RANGEを抽出
            range_match = re.search(r"[（(]([^)）]+)[)）]", raw_size)
            if range_match:
                size_range = range_match.group(1).strip()

            # SAMPLE SIZE: "#27.0" -> "27.0"（括弧を除いた部分から数値を抽出、小数点第一位まで）
            size_part = re.sub(r"[（(][^)）]*[)）]", "", raw_size)  # 全角・半角括弧を除去
            size_part = size_part.replace("#", "").strip()
            try:
                # 小数点第一位まで表示
                sample_size = f"{float(size_part):.1f}"
            except:
                sample_size = size_part

        customer = metadata.get("customer") or "MIZUNO"
        last_no = metadata.get("last_no") or ""
        sample_no = metadata.get("sample_no") or ""

    return {
        # 基本情報
        "season": "26SS",
        "customer": customer,
        "plan_no_prefix": sample_no,  # 色コードは自動付加
        # 製品情報
        "category": "",
        "nickname": "",
        "gender": "",
        # サイズ・仕様
        "sample_size": sample_size,
        "size_range": size_range,
        "last": last_no,
        # 生産情報
        "country": "VIETNAM",
        "factory": "MEC",
    }


def main():
    st.set_page_config(
        page_title="Factory Spec Converter",
        page_icon="",
        layout="wide"
    )

    init_session_state()

    # プロジェクトディレクトリ
    base_dir = Path(__file__).parent.parent
    config_dir = base_dir / "config"
    default_template = base_dir / "data" / "sample_format.xlsx"
    default_output = base_dir / "outputs"
    default_factory = base_dir / "data" / "factory_spec.xlsx"

    st.title("Factory Spec Converter")
    st.markdown("工場スペック（中国語）→ Mizuno / Mikihouse フォーマット 自動変換ツール")

    # タブのスタイリング（アクティブタブを強調）
    st.markdown("""
    <style>
    /* タブのフォントサイズを大きく */
    .stTabs [data-baseweb="tab-list"] button {
        font-size: 1.1rem;
        font-weight: 500;
        padding: 12px 24px;
    }
    /* アクティブタブを強調 */
    .stTabs [data-baseweb="tab-list"] button[aria-selected="true"] {
        font-weight: 700;
        background-color: rgba(28, 131, 225, 0.1);
        border-radius: 8px 8px 0 0;
    }
    </style>
    """, unsafe_allow_html=True)

    # タブで出力フォーマット選択（UI/UX: シンプルなラベルで視認性確保）
    tab_mizuno, tab_mikihouse = st.tabs(["Mizuno", "Mikihouse"])

    # サイドバー: 詳細設定のみ（通常は触らない設定）
    with st.sidebar:
        st.header("詳細設定")
        st.caption("通常は変更不要です")

        with st.expander("パス設定", expanded=False):
            template_path = st.text_input(
                "テンプレートファイル",
                value=str(default_template),
                help="出力フォーマットのテンプレート"
            )

            output_dir = st.text_input(
                "出力ディレクトリ",
                value=str(default_output),
                help="変換結果の保存先"
            )

        with st.expander("変換オプション", expanded=False):
            fuzzy_threshold = st.slider(
                "Fuzzy Match 閾値 (%)",
                min_value=50,
                max_value=100,
                value=80,
                step=5,
                help="部品名の類似度マッチング閾値"
            )

            st.divider()

            use_llm = st.checkbox(
                "LLM補完を使用",
                value=False,
                help="Ollama を使用して未知の部品名を推測"
            )

            if use_llm:
                st.info("Ollamaのインストールが必要です")
                llm_url = st.text_input(
                    "Ollama API URL",
                    value="http://localhost:11434/api/generate"
                )
                llm_model = st.text_input(
                    "LLM モデル",
                    value="qwen2.5:7b"
                )
                llm_confidence = st.slider(
                    "LLM Confidence閾値",
                    min_value=0.5,
                    max_value=1.0,
                    value=0.7,
                    step=0.05
                )
            else:
                llm_url = None
                llm_model = None
                llm_confidence = 0.7

    # ========================================
    # Mizuno タブ
    # ========================================
    with tab_mizuno:
        st.header("1. ファイルを選択")

        uploaded_file_mizuno = st.file_uploader(
            "factory_spec.xlsx をアップロード",
            type=["xlsx"],
            help="変換元の中国語工場仕様書",
            key="uploader_mizuno"
        )

        # ファイル変更検出
        current_file_id = uploaded_file_mizuno.file_id if uploaded_file_mizuno else None
        if current_file_id != st.session_state.last_uploaded_file:
            if st.session_state.last_uploaded_file is not None:
                clear_parse_state()
            st.session_state.last_uploaded_file = current_file_id

        # ファイル状態の表示
        if uploaded_file_mizuno:
            st.success(f"選択中: {uploaded_file_mizuno.name}")
        elif default_factory.exists():
            st.info(f"デフォルトファイルを使用: {default_factory.name}")
        else:
            st.warning("ファイルを選択してください")

        # ファイル読み込みボタン
        parse_clicked_mizuno = st.button(
            "ファイルを読み込む",
            type="secondary",
            use_container_width=True,
            disabled=not (uploaded_file_mizuno or default_factory.exists()),
            key="parse_mizuno"
        )

        if parse_clicked_mizuno:
            st.session_state.output_format = "Mizuno"
            st.session_state.conversion_result = None
            st.session_state.unknown_parts = []
            st.session_state.spec_parsed = False
            st.session_state.metadata_values = None
            if st.session_state.temp_file_path and Path(st.session_state.temp_file_path).exists():
                try:
                    Path(st.session_state.temp_file_path).unlink()
                except Exception:
                    pass
                st.session_state.temp_file_path = None

            try:
                if uploaded_file_mizuno:
                    temp_path = Path(output_dir) / "temp_factory_spec.xlsx"
                    Path(output_dir).mkdir(parents=True, exist_ok=True)
                    with open(temp_path, "wb") as f:
                        f.write(uploaded_file_mizuno.getvalue())
                    factory_path = temp_path
                    st.session_state.temp_file_path = str(temp_path)
                else:
                    factory_path = default_factory
                    st.session_state.temp_file_path = str(default_factory)

                with st.spinner("ファイルを解析中..."):
                    spec = parse_factory_spec(factory_path)
                    st.session_state.parsed_spec = factory_spec_to_dict(spec)
                    st.session_state.factory_spec_obj = spec
                    st.session_state.spec_parsed = True
                    st.session_state.metadata_values = get_default_metadata(st.session_state.parsed_spec)

                st.success("ファイルの読み込みが完了しました")
                st.rerun()

            except Exception as e:
                japanese_msg = get_japanese_error_message(e)
                st.error(f"⚠️ {japanese_msg}")
                import traceback
                with st.expander("詳細エラー情報（技術者向け）"):
                    st.code(traceback.format_exc())

        # メタデータ編集セクション（Mizuno）
        if st.session_state.spec_parsed and st.session_state.metadata_values and st.session_state.output_format == "Mizuno":
            st.divider()
            st.header("2. メタデータ編集")
            st.caption("変換前に各項目を確認・編集できます")

            mv = st.session_state.metadata_values

            # 基本情報グループ
            st.subheader("基本情報")
            col1, col2, col3 = st.columns(3)
            with col1:
                mv["season"] = st.text_input(
                    "SEASON", value=mv["season"], key="meta_season",
                    help="シーズンコード（例: 26SS）"
                )
            with col2:
                mv["customer"] = st.text_input(
                    "CUSTOMER", value=mv["customer"], key="meta_customer",
                    help="顧客名"
                )
            with col3:
                mv["plan_no_prefix"] = st.text_input(
                    "PLAN NO. (プレフィックス)", value=mv["plan_no_prefix"], key="meta_plan_no",
                    help="色コードは自動で付加されます"
                )

            # 製品情報グループ
            st.subheader("製品情報")
            col1, col2, col3 = st.columns(3)
            with col1:
                mv["category"] = st.text_input(
                    "CATEGORY", value=mv["category"], key="meta_category",
                    placeholder="例: RUNNING", help="製品カテゴリ"
                )
            with col2:
                mv["nickname"] = st.text_input(
                    "NICKNAME", value=mv["nickname"], key="meta_nickname",
                    placeholder="例: WAVE FRD WP", help="製品ニックネーム"
                )
            with col3:
                gender_options = ["", "MEN'S", "WOMEN'S", "UNISEX", "JUNIOR", "KIDS", "INFANT"]
                mv["gender"] = st.selectbox(
                    "GENDER", options=gender_options,
                    index=gender_options.index(mv["gender"]) if mv["gender"] in gender_options else 0,
                    key="meta_gender", help="性別区分"
                )

            # サイズ・仕様グループ
            st.subheader("サイズ・仕様")
            col1, col2, col3 = st.columns(3)
            with col1:
                mv["sample_size"] = st.text_input(
                    "SAMPLE SIZE", value=mv["sample_size"], key="meta_sample_size",
                    help="サンプルサイズ"
                )
            with col2:
                mv["size_range"] = st.text_input(
                    "SIZE RANGE", value=mv["size_range"], key="meta_size_range",
                    placeholder="例: 25.0-29.0", help="サイズ範囲"
                )
            with col3:
                mv["last"] = st.text_input(
                    "LAST", value=mv["last"], key="meta_last",
                    help="ラスト番号"
                )

            # 生産情報グループ（折りたたみ）
            with st.expander("生産情報", expanded=False):
                col1, col2 = st.columns(2)
                with col1:
                    mv["country"] = st.text_input(
                        "COUNTRY", value=mv["country"], key="meta_country",
                        help="生産国"
                    )
                with col2:
                    mv["factory"] = st.text_input(
                        "FACTORY", value=mv["factory"], key="meta_factory",
                        help="工場コード"
                    )

            st.session_state.metadata_values = mv

            # 変換ボタン（Mizuno）
            st.divider()
            st.header("3. 変換実行")

            # 出力ファイル名（タスクフロー上、変換直前に配置）
            output_filename_mizuno = st.text_input(
                "出力ファイル名",
                value="mizuno_generated.xlsx",
                help="生成されるExcelファイルの名前",
                key="output_filename_mizuno"
            )
            if output_filename_mizuno and not output_filename_mizuno.endswith(".xlsx"):
                output_filename_mizuno = output_filename_mizuno + ".xlsx"

            convert_clicked_mizuno = st.button(
                "変換開始",
                type="primary",
                use_container_width=True,
                key="convert_mizuno"
            )

            if convert_clicked_mizuno:
                st.session_state.conversion_result = None
                st.session_state.unknown_parts = []

                progress_bar = st.progress(0, text="準備中...")
                status_text = st.empty()

                try:
                    progress_bar.progress(20, text="準備中...")
                    status_text.info("変換を準備しています...")

                    spec = st.session_state.factory_spec_obj

                    progress_bar.progress(50, text="Excel ファイルを生成中...")
                    status_text.info("Mizunoフォーマットに変換しています...")

                    config = GenerationConfig(
                        use_llm=use_llm,
                        llm_confidence_threshold=llm_confidence if use_llm else 0.7,
                        fuzzy_threshold=float(fuzzy_threshold)
                    )

                    generator = WorkbookGenerator(
                        template_path=template_path,
                        output_dir=output_dir,
                        config_dir=config_dir,
                        config=config
                    )

                    metadata_overrides = st.session_state.metadata_values
                    output_path, unknown_parts = generator.generate(
                        spec, output_filename_mizuno, metadata_overrides=metadata_overrides
                    )

                    progress_bar.progress(100, text="完了")
                    status_text.empty()

                    st.session_state.conversion_result = output_path
                    st.session_state.unknown_parts = unknown_parts
                    st.success("変換が完了しました")

                except Exception as e:
                    progress_bar.empty()
                    status_text.empty()
                    japanese_msg = get_japanese_error_message(e)
                    st.error(f"⚠️ {japanese_msg}")
                    import traceback
                    with st.expander("詳細エラー情報（技術者向け）"):
                        st.markdown(f"**エラー種類:** `{type(e).__name__}`")
                        st.markdown(f"**元のメッセージ:** {str(e)}")
                        st.divider()
                        st.code(traceback.format_exc())

    # ========================================
    # Mikihouse タブ
    # ========================================
    with tab_mikihouse:
        st.header("1. ファイルを選択")

        uploaded_file_mikihouse = st.file_uploader(
            "factory_spec.xlsx をアップロード",
            type=["xlsx"],
            help="変換元の中国語工場仕様書",
            key="uploader_mikihouse"
        )

        # ファイル状態の表示
        if uploaded_file_mikihouse:
            st.success(f"選択中: {uploaded_file_mikihouse.name}")
        elif default_factory.exists():
            st.info(f"デフォルトファイルを使用: {default_factory.name}")
        else:
            st.warning("ファイルを選択してください")

        # 識別子入力（Mikihouse固有）
        st.divider()
        st.header("2. 識別子入力")
        st.session_state.mikihouse_identifier = st.text_input(
            "識別子 (F1セル)",
            value=st.session_state.mikihouse_identifier,
            placeholder="例: M004-01",
            help="出力ファイルのF1セルに表示される識別子",
            key="mikihouse_id_input"
        )

        # 変換ボタン（Mikihouse）
        st.divider()
        st.header("3. 変換実行")

        # 出力ファイル名（タスクフロー上、変換直前に配置）
        output_filename_mikihouse = st.text_input(
            "出力ファイル名",
            value="mikihouse_generated.xlsx",
            help="生成されるExcelファイルの名前",
            key="output_filename_mikihouse"
        )
        if output_filename_mikihouse and not output_filename_mikihouse.endswith(".xlsx"):
            output_filename_mikihouse = output_filename_mikihouse + ".xlsx"

        convert_clicked_mikihouse = st.button(
            "変換開始",
            type="primary",
            use_container_width=True,
            disabled=not (uploaded_file_mikihouse or default_factory.exists()),
            key="convert_mikihouse"
        )

        if convert_clicked_mikihouse:
            st.session_state.output_format = "Mikihouse"
            st.session_state.conversion_result = None
            st.session_state.unknown_parts = []

            progress_bar = st.progress(0, text="準備中...")
            status_text = st.empty()

            try:
                progress_bar.progress(20, text="ファイルを準備中...")
                status_text.info("変換を準備しています...")

                # ファイル準備
                if uploaded_file_mikihouse:
                    temp_path = Path(output_dir) / "temp_factory_spec_mh.xlsx"
                    Path(output_dir).mkdir(parents=True, exist_ok=True)
                    with open(temp_path, "wb") as f:
                        f.write(uploaded_file_mikihouse.getvalue())
                    input_path = str(temp_path)
                else:
                    input_path = str(default_factory)

                progress_bar.progress(50, text="Excel ファイルを生成中...")
                status_text.info("Mikihouseフォーマットに変換しています...")

                from generate_workbook_mikihouse import generate_mikihouse_workbook

                identifier = st.session_state.mikihouse_identifier
                output_path, unknown_parts = generate_mikihouse_workbook(
                    input_path=input_path,
                    output_dir=output_dir,
                    config_dir=config_dir,
                    identifier=identifier,
                    output_filename=output_filename_mikihouse
                )

                progress_bar.progress(100, text="完了")
                status_text.empty()

                st.session_state.conversion_result = output_path
                st.session_state.unknown_parts = unknown_parts
                st.success("変換が完了しました")

            except Exception as e:
                progress_bar.empty()
                status_text.empty()
                japanese_msg = get_japanese_error_message(e)
                st.error(f"⚠️ {japanese_msg}")
                import traceback
                with st.expander("詳細エラー情報（技術者向け）"):
                    st.markdown(f"**エラー種類:** `{type(e).__name__}`")
                    st.markdown(f"**元のメッセージ:** {str(e)}")
                    st.divider()
                    st.code(traceback.format_exc())

    # 結果表示エリア
    if st.session_state.conversion_result:
        st.divider()
        st.header("4. 変換結果")

        output_file = Path(st.session_state.conversion_result)

        col1, col2 = st.columns([3, 1])
        with col1:
            st.text(f"出力ファイル: {output_file.name}")
        with col2:
            if output_file.exists():
                with open(output_file, "rb") as f:
                    st.download_button(
                        "ダウンロード",
                        data=f.read(),
                        file_name=output_file.name,
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        type="primary",
                        use_container_width=True
                    )

    # Unknown Parts セクション
    if st.session_state.unknown_parts:
        st.divider()
        st.header("未知の部品")
        st.warning(f"{len(st.session_state.unknown_parts)} 件の部品がマッチングできませんでした")
        st.caption("「部位名管理」ページで部品を追加してください")

        for i, part in enumerate(st.session_state.unknown_parts):
            # Mizuno形式とMikihouse形式の両方に対応
            if "no" in part:
                # Mizuno形式: {no, cn_name, material, best_match}
                with st.expander(f"{part['no']}. {part['cn_name']}"):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.write(f"**材料:** {part.get('material', 'N/A')[:100]}")
                    with col2:
                        st.write(f"**最も近いマッチ:** {part['best_match']['en_name']}")
                        st.write(f"**信頼度:** {part['best_match']['confidence']:.2%}")
            else:
                # Mikihouse形式: {cn_name, match_result}
                cn_name = part.get("cn_name", "不明")
                match_result = part.get("match_result")
                with st.expander(f"{i+1}. {cn_name}"):
                    if match_result:
                        st.write(f"**最も近いマッチ:** {match_result.en_name}")
                        st.write(f"**信頼度:** {match_result.confidence:.2%}")
                    else:
                        st.write("マッチ候補なし")

    # フッター（部位名管理と統一）
    st.divider()
    st.caption("Factory Spec Converter v1.1")


if __name__ == "__main__":
    main()
