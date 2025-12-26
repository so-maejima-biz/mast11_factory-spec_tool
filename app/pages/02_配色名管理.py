"""
配色名管理
==============
color_mapping.json と tpg_codes.json のCRUD管理画面

UI/UXガイドライン準拠:
- Hickの法則: タブでカテゴリ分け（色変換 / TPGコード）
- Fittsの法則: 保存ボタンを目立つ位置に配置
- 一貫性: 部位名管理と同じ操作感
- フィードバック: 保存完了、エラー時のメッセージ表示
- エラー防止: 重複チェック、削除確認
- 記憶より再認: placeholderで例示
"""

import sys
from pathlib import Path

import streamlit as st

# srcディレクトリをパスに追加
src_dir = Path(__file__).parent.parent.parent / "src"
sys.path.insert(0, str(src_dir))

from config_loader import ConfigLoader


def get_config_loader() -> ConfigLoader:
    """ConfigLoaderを取得"""
    config_dir = Path(__file__).parent.parent.parent / "config"
    return ConfigLoader(config_dir)


def init_session_state():
    """セッション状態を初期化"""
    if "color_mapping_data" not in st.session_state:
        loader = get_config_loader()
        st.session_state.color_mapping_data = loader.load_color_mapping()
        st.session_state.original_color_mapping = st.session_state.color_mapping_data.copy()

    if "tpg_codes_data" not in st.session_state:
        loader = get_config_loader()
        st.session_state.tpg_codes_data = loader.load_tpg_codes()
        st.session_state.original_tpg_codes = st.session_state.tpg_codes_data.copy()

    # 色変換タブ用
    if "color_edit_key" not in st.session_state:
        st.session_state.color_edit_key = None
    if "color_delete_key" not in st.session_state:
        st.session_state.color_delete_key = None
    if "show_color_add_form" not in st.session_state:
        st.session_state.show_color_add_form = False

    # TPGコードタブ用
    if "tpg_edit_key" not in st.session_state:
        st.session_state.tpg_edit_key = None
    if "tpg_delete_key" not in st.session_state:
        st.session_state.tpg_delete_key = None
    if "show_tpg_add_form" not in st.session_state:
        st.session_state.show_tpg_add_form = False


def has_color_changes() -> bool:
    """色変換に未保存の変更があるか"""
    return st.session_state.color_mapping_data != st.session_state.original_color_mapping


def has_tpg_changes() -> bool:
    """TPGコードに未保存の変更があるか"""
    return st.session_state.tpg_codes_data != st.session_state.original_tpg_codes


def save_color_mapping():
    """色変換を保存"""
    loader = get_config_loader()
    loader.save_color_mapping(st.session_state.color_mapping_data)
    st.session_state.original_color_mapping = st.session_state.color_mapping_data.copy()
    st.success("色変換設定を保存しました")


def save_tpg_codes():
    """TPGコードを保存"""
    loader = get_config_loader()
    loader.save_tpg_codes(st.session_state.tpg_codes_data)
    st.session_state.original_tpg_codes = st.session_state.tpg_codes_data.copy()
    st.success("TPGコード辞書を保存しました")


def reload_all():
    """全データを再読み込み"""
    loader = get_config_loader()
    loader.clear_cache()
    st.session_state.color_mapping_data = loader.load_color_mapping()
    st.session_state.original_color_mapping = st.session_state.color_mapping_data.copy()
    st.session_state.tpg_codes_data = loader.load_tpg_codes()
    st.session_state.original_tpg_codes = st.session_state.tpg_codes_data.copy()
    # 編集状態をリセット
    st.session_state.color_edit_key = None
    st.session_state.color_delete_key = None
    st.session_state.show_color_add_form = False
    st.session_state.tpg_edit_key = None
    st.session_state.tpg_delete_key = None
    st.session_state.show_tpg_add_form = False


# =====================
# 色変換タブ
# =====================
def render_color_mapping_tab():
    """色変換タブを描画"""

    # 未保存警告
    if has_color_changes():
        st.warning("未保存の変更があります。「保存」ボタンをクリックして保存してください。")

    # アクションボタン
    col1, col2, col3, col4 = st.columns([1, 1, 1, 3])
    with col1:
        if st.button("新規追加", type="primary", use_container_width=True, key="color_add_btn"):
            st.session_state.show_color_add_form = True
            st.session_state.color_edit_key = None
    with col2:
        if st.button("保存", use_container_width=True, disabled=not has_color_changes(), key="color_save_btn"):
            save_color_mapping()
    with col3:
        if st.button("再読み込み", use_container_width=True, key="color_reload_btn"):
            reload_all()
            st.rerun()

    st.divider()

    # 新規追加フォーム
    if st.session_state.show_color_add_form:
        st.subheader("新規色を追加")
        render_color_add_form()
        st.divider()

    # フィルタ
    st.subheader("色変換一覧")
    search_text = st.text_input(
        "検索",
        placeholder="中国語名または英語名で検索...",
        key="color_search"
    )

    # フィルタリング
    filtered_items = []
    for cn_name, info in st.session_state.color_mapping_data.items():
        if search_text:
            search_lower = search_text.lower()
            cn_match = search_lower in cn_name.lower()
            en_match = search_lower in info.get("en", "").lower()
            if not (cn_match or en_match):
                continue
        filtered_items.append((cn_name, info))

    st.caption(f"{len(filtered_items)} 件表示 / 全 {len(st.session_state.color_mapping_data)} 件")

    # ヘッダー
    header_col1, header_col2, header_col3, header_col4 = st.columns([2, 2, 2, 1])
    with header_col1:
        st.markdown("**中国語名**")
    with header_col2:
        st.markdown("**英語名**")
    with header_col3:
        st.markdown("**Color No.**")
    with header_col4:
        st.markdown("**操作**")

    st.divider()

    # 一覧表示
    for cn_name, info in filtered_items:
        is_editing = st.session_state.color_edit_key == cn_name
        is_deleting = st.session_state.color_delete_key == cn_name

        if is_editing:
            render_color_edit_form(cn_name, info)
        elif is_deleting:
            render_color_delete_confirm(cn_name, info)
        else:
            render_color_row(cn_name, info)

        st.divider()


def render_color_add_form():
    """色追加フォーム"""
    col1, col2 = st.columns(2)

    with col1:
        new_cn_name = st.text_input(
            "中国語名 *",
            key="new_color_cn",
            placeholder="例: 红"
        )
        new_en_name = st.text_input(
            "英語名 *",
            key="new_color_en",
            placeholder="例: RED"
        )

    with col2:
        new_color_no = st.text_input(
            "Color No.（任意）",
            key="new_color_no",
            placeholder="例: RED（TPGコードがない場合は英語名と同じに）",
            help="空欄の場合は「−」として出力されます"
        )

    btn_col1, btn_col2 = st.columns([1, 5])
    with btn_col1:
        if st.button("追加", type="primary", key="add_color_submit"):
            errors = validate_color_entry(new_cn_name, new_en_name)
            if errors:
                for err in errors:
                    st.error(err)
            else:
                st.session_state.color_mapping_data[new_cn_name] = {
                    "en": new_en_name.strip().upper(),
                    "color_no": new_color_no.strip() if new_color_no.strip() else None
                }
                st.session_state.show_color_add_form = False
                st.success("色を追加しました")
                st.rerun()
    with btn_col2:
        if st.button("キャンセル", key="add_color_cancel"):
            st.session_state.show_color_add_form = False
            st.rerun()


def render_color_edit_form(cn_name: str, info: dict):
    """色編集フォーム"""
    st.markdown(f"**編集中: {cn_name}**")

    col1, col2 = st.columns(2)
    with col1:
        # 中国語名は変更可能（キーを変更）
        edit_cn_name = st.text_input(
            "中国語名 *",
            value=cn_name,
            key=f"edit_color_cn_{cn_name}"
        )
        edit_en_name = st.text_input(
            "英語名 *",
            value=info.get("en", ""),
            key=f"edit_color_en_{cn_name}"
        )

    with col2:
        edit_color_no = st.text_input(
            "Color No.（任意）",
            value=info.get("color_no", "") or "",
            key=f"edit_color_no_{cn_name}",
            help="空欄の場合は「−」として出力されます"
        )

    btn_col1, btn_col2 = st.columns([1, 5])
    with btn_col1:
        if st.button("更新", type="primary", key=f"update_color_{cn_name}"):
            errors = validate_color_entry(edit_cn_name, edit_en_name, exclude_key=cn_name)
            if errors:
                for err in errors:
                    st.error(err)
            else:
                # 古いキーを削除して新しいキーで追加
                if cn_name != edit_cn_name:
                    del st.session_state.color_mapping_data[cn_name]
                st.session_state.color_mapping_data[edit_cn_name] = {
                    "en": edit_en_name.strip().upper(),
                    "color_no": edit_color_no.strip() if edit_color_no.strip() else None
                }
                st.session_state.color_edit_key = None
                st.success("更新しました")
                st.rerun()
    with btn_col2:
        if st.button("キャンセル", key=f"cancel_color_{cn_name}"):
            st.session_state.color_edit_key = None
            st.rerun()


def render_color_delete_confirm(cn_name: str, info: dict):
    """色削除確認"""
    st.error(f"「{cn_name}」（{info.get('en', '')}）を削除しますか？")

    btn_col1, btn_col2 = st.columns([1, 5])
    with btn_col1:
        if st.button("削除する", type="primary", key=f"confirm_delete_color_{cn_name}"):
            del st.session_state.color_mapping_data[cn_name]
            st.session_state.color_delete_key = None
            st.success("削除しました")
            st.rerun()
    with btn_col2:
        if st.button("キャンセル", key=f"cancel_delete_color_{cn_name}"):
            st.session_state.color_delete_key = None
            st.rerun()


def render_color_row(cn_name: str, info: dict):
    """色行を表示"""
    col1, col2, col3, col4 = st.columns([2, 2, 2, 1])

    with col1:
        st.text(cn_name)
    with col2:
        st.text(info.get("en", ""))
    with col3:
        color_no = info.get("color_no")
        st.text(color_no if color_no else "−")
    with col4:
        btn_col1, btn_col2 = st.columns(2)
        with btn_col1:
            if st.button("編集", key=f"edit_color_btn_{cn_name}"):
                st.session_state.color_edit_key = cn_name
                st.session_state.color_delete_key = None
                st.rerun()
        with btn_col2:
            if st.button("削除", key=f"delete_color_btn_{cn_name}"):
                st.session_state.color_delete_key = cn_name
                st.session_state.color_edit_key = None
                st.rerun()


def validate_color_entry(cn_name: str, en_name: str, exclude_key: str = None) -> list[str]:
    """色エントリをバリデーション"""
    errors = []

    if not cn_name or not cn_name.strip():
        errors.append("中国語名は必須です")
    if not en_name or not en_name.strip():
        errors.append("英語名は必須です")

    # 重複チェック
    if cn_name and cn_name.strip():
        cn_name_stripped = cn_name.strip()
        if cn_name_stripped != exclude_key and cn_name_stripped in st.session_state.color_mapping_data:
            errors.append(f"中国語名「{cn_name_stripped}」は既に登録されています")

    return errors


# =====================
# TPGコードタブ
# =====================
def render_tpg_codes_tab():
    """TPGコードタブを描画"""

    # 未保存警告
    if has_tpg_changes():
        st.warning("未保存の変更があります。「保存」ボタンをクリックして保存してください。")

    # アクションボタン
    col1, col2, col3, col4 = st.columns([1, 1, 1, 3])
    with col1:
        if st.button("新規追加", type="primary", use_container_width=True, key="tpg_add_btn"):
            st.session_state.show_tpg_add_form = True
            st.session_state.tpg_edit_key = None
    with col2:
        if st.button("保存", use_container_width=True, disabled=not has_tpg_changes(), key="tpg_save_btn"):
            save_tpg_codes()
    with col3:
        if st.button("再読み込み", use_container_width=True, key="tpg_reload_btn"):
            reload_all()
            st.rerun()

    st.divider()

    # 新規追加フォーム
    if st.session_state.show_tpg_add_form:
        st.subheader("新規TPGコードを追加")
        render_tpg_add_form()
        st.divider()

    # フィルタ
    st.subheader("TPGコード一覧")
    search_text = st.text_input(
        "検索",
        placeholder="コードまたは色名で検索...",
        key="tpg_search"
    )

    # フィルタリング
    filtered_items = []
    for code, color_name in st.session_state.tpg_codes_data.items():
        if search_text:
            search_lower = search_text.lower()
            code_match = search_lower in code.lower()
            name_match = search_lower in color_name.lower()
            if not (code_match or name_match):
                continue
        filtered_items.append((code, color_name))

    # コード順でソート
    filtered_items.sort(key=lambda x: x[0])

    st.caption(f"{len(filtered_items)} 件表示 / 全 {len(st.session_state.tpg_codes_data)} 件")

    # ヘッダー
    header_col1, header_col2, header_col3 = st.columns([2, 3, 1])
    with header_col1:
        st.markdown("**TPGコード**")
    with header_col2:
        st.markdown("**色名**")
    with header_col3:
        st.markdown("**操作**")

    st.divider()

    # 一覧表示（ページネーション）
    items_per_page = 50
    total_pages = max(1, (len(filtered_items) + items_per_page - 1) // items_per_page)

    if "tpg_page" not in st.session_state:
        st.session_state.tpg_page = 0

    # ページネーションコントロール
    if total_pages > 1:
        page_col1, page_col2, page_col3 = st.columns([1, 2, 1])
        with page_col1:
            if st.button("← 前へ", disabled=st.session_state.tpg_page == 0, key="tpg_prev"):
                st.session_state.tpg_page -= 1
                st.rerun()
        with page_col2:
            st.markdown(f"<center>ページ {st.session_state.tpg_page + 1} / {total_pages}</center>",
                        unsafe_allow_html=True)
        with page_col3:
            if st.button("次へ →", disabled=st.session_state.tpg_page >= total_pages - 1, key="tpg_next"):
                st.session_state.tpg_page += 1
                st.rerun()
        st.divider()

    # 現在ページのアイテム
    start_idx = st.session_state.tpg_page * items_per_page
    end_idx = min(start_idx + items_per_page, len(filtered_items))
    page_items = filtered_items[start_idx:end_idx]

    for code, color_name in page_items:
        is_editing = st.session_state.tpg_edit_key == code
        is_deleting = st.session_state.tpg_delete_key == code

        if is_editing:
            render_tpg_edit_form(code, color_name)
        elif is_deleting:
            render_tpg_delete_confirm(code, color_name)
        else:
            render_tpg_row(code, color_name)

        st.divider()


def render_tpg_add_form():
    """TPGコード追加フォーム"""
    col1, col2 = st.columns(2)

    with col1:
        new_code = st.text_input(
            "TPGコード *",
            key="new_tpg_code",
            placeholder="例: 19-4052",
            help="形式: XX-XXXX（数字2桁-数字4桁）"
        )

    with col2:
        new_color_name = st.text_input(
            "色名 *",
            key="new_tpg_name",
            placeholder="例: CLASSIC BLUE",
            help="英語大文字で入力"
        )

    btn_col1, btn_col2 = st.columns([1, 5])
    with btn_col1:
        if st.button("追加", type="primary", key="add_tpg_submit"):
            errors = validate_tpg_entry(new_code, new_color_name)
            if errors:
                for err in errors:
                    st.error(err)
            else:
                st.session_state.tpg_codes_data[new_code.strip()] = new_color_name.strip().upper()
                st.session_state.show_tpg_add_form = False
                st.success("TPGコードを追加しました")
                st.rerun()
    with btn_col2:
        if st.button("キャンセル", key="add_tpg_cancel"):
            st.session_state.show_tpg_add_form = False
            st.rerun()


def render_tpg_edit_form(code: str, color_name: str):
    """TPGコード編集フォーム"""
    st.markdown(f"**編集中: {code}**")

    col1, col2 = st.columns(2)
    with col1:
        edit_code = st.text_input(
            "TPGコード *",
            value=code,
            key=f"edit_tpg_code_{code}",
            help="形式: XX-XXXX（数字2桁-数字4桁）"
        )

    with col2:
        edit_color_name = st.text_input(
            "色名 *",
            value=color_name,
            key=f"edit_tpg_name_{code}"
        )

    btn_col1, btn_col2 = st.columns([1, 5])
    with btn_col1:
        if st.button("更新", type="primary", key=f"update_tpg_{code}"):
            errors = validate_tpg_entry(edit_code, edit_color_name, exclude_key=code)
            if errors:
                for err in errors:
                    st.error(err)
            else:
                # 古いキーを削除して新しいキーで追加
                if code != edit_code.strip():
                    del st.session_state.tpg_codes_data[code]
                st.session_state.tpg_codes_data[edit_code.strip()] = edit_color_name.strip().upper()
                st.session_state.tpg_edit_key = None
                st.success("更新しました")
                st.rerun()
    with btn_col2:
        if st.button("キャンセル", key=f"cancel_tpg_{code}"):
            st.session_state.tpg_edit_key = None
            st.rerun()


def render_tpg_delete_confirm(code: str, color_name: str):
    """TPGコード削除確認"""
    st.error(f"「{code}」（{color_name}）を削除しますか？")

    btn_col1, btn_col2 = st.columns([1, 5])
    with btn_col1:
        if st.button("削除する", type="primary", key=f"confirm_delete_tpg_{code}"):
            del st.session_state.tpg_codes_data[code]
            st.session_state.tpg_delete_key = None
            st.success("削除しました")
            st.rerun()
    with btn_col2:
        if st.button("キャンセル", key=f"cancel_delete_tpg_{code}"):
            st.session_state.tpg_delete_key = None
            st.rerun()


def render_tpg_row(code: str, color_name: str):
    """TPGコード行を表示"""
    col1, col2, col3 = st.columns([2, 3, 1])

    with col1:
        st.text(code)
    with col2:
        st.text(color_name)
    with col3:
        btn_col1, btn_col2 = st.columns(2)
        with btn_col1:
            if st.button("編集", key=f"edit_tpg_btn_{code}"):
                st.session_state.tpg_edit_key = code
                st.session_state.tpg_delete_key = None
                st.rerun()
        with btn_col2:
            if st.button("削除", key=f"delete_tpg_btn_{code}"):
                st.session_state.tpg_delete_key = code
                st.session_state.tpg_edit_key = None
                st.rerun()


def validate_tpg_entry(code: str, color_name: str, exclude_key: str = None) -> list[str]:
    """TPGコードエントリをバリデーション"""
    import re

    errors = []

    if not code or not code.strip():
        errors.append("TPGコードは必須です")
    elif not re.match(r"^\d{2}-\d{4}$", code.strip()):
        errors.append("TPGコードの形式が正しくありません（例: 19-4052）")

    if not color_name or not color_name.strip():
        errors.append("色名は必須です")

    # 重複チェック
    if code and code.strip():
        code_stripped = code.strip()
        if code_stripped != exclude_key and code_stripped in st.session_state.tpg_codes_data:
            errors.append(f"TPGコード「{code_stripped}」は既に登録されています")

    return errors


# =====================
# メイン
# =====================
def main():
    st.set_page_config(
        page_title="配色名管理",
        page_icon="",
        layout="wide"
    )

    init_session_state()

    st.title("配色名管理")
    st.markdown("色の変換設定を編集できます")

    # タブ（Hickの法則: カテゴリ分けで選択肢を整理）
    tab1, tab2 = st.tabs(["色変換", "TPGコード"])

    with tab1:
        st.markdown("**中国語色名 → 英語名** の変換辞書")
        render_color_mapping_tab()

    with tab2:
        st.markdown("**TPGコード → 色名** の変換辞書（約200件）")
        render_tpg_codes_tab()

    # フッター
    st.divider()
    st.caption("Factory Spec Converter - 配色名管理")


if __name__ == "__main__":
    main()
