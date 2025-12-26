"""
部位名管理
==============
parts_master.json のCRUD管理画面

UI/UXガイドライン準拠:
- フォーム/入力UX: 選択に置き換える（section, uom はドロップダウン）
- エラー防止: 必須バリデーション、重複チェック、削除確認
- フィードバック: 保存完了、エラー時のメッセージ表示
- 記憶より再認: cn_names入力時にplaceholderで例示
- 状態の可視化: 未保存変更がある場合に警告表示
"""

import sys
from pathlib import Path

import streamlit as st

# srcディレクトリをパスに追加
src_dir = Path(__file__).parent.parent.parent / "src"
sys.path.insert(0, str(src_dir))

from config_loader import ConfigLoader

# 定数
SECTIONS = ["UPPER", "BOTTOM", "SUNDRIES"]
UOMS = ["Y", "PCS", "PRS", "SET", "ROLL"]


def get_config_loader() -> ConfigLoader:
    """ConfigLoaderを取得"""
    config_dir = Path(__file__).parent.parent.parent / "config"
    return ConfigLoader(config_dir)


def init_session_state():
    """セッション状態を初期化"""
    if "parts_data" not in st.session_state:
        loader = get_config_loader()
        st.session_state.parts_data = loader.load_parts_master()
        st.session_state.original_parts_data = [p.copy() for p in st.session_state.parts_data]
    if "edit_index" not in st.session_state:
        st.session_state.edit_index = None
    if "show_add_form" not in st.session_state:
        st.session_state.show_add_form = False
    if "delete_confirm" not in st.session_state:
        st.session_state.delete_confirm = None


def has_unsaved_changes() -> bool:
    """未保存の変更があるか確認"""
    return st.session_state.parts_data != st.session_state.original_parts_data


def save_parts():
    """部品マスタを保存"""
    loader = get_config_loader()
    loader.save_parts_master(st.session_state.parts_data)
    st.session_state.original_parts_data = [p.copy() for p in st.session_state.parts_data]
    st.success("保存しました")


def reload_parts():
    """部品マスタを再読み込み"""
    loader = get_config_loader()
    loader.clear_cache()
    st.session_state.parts_data = loader.load_parts_master()
    st.session_state.original_parts_data = [p.copy() for p in st.session_state.parts_data]
    st.session_state.edit_index = None
    st.session_state.show_add_form = False
    st.session_state.delete_confirm = None


def get_all_cn_names() -> set:
    """登録済みの全cn_namesを取得"""
    all_names = set()
    for part in st.session_state.parts_data:
        all_names.update(part.get("cn_names", []))
    return all_names


def validate_part(part: dict, exclude_index: int = None) -> list[str]:
    """部品データをバリデーション"""
    errors = []

    # 必須チェック
    if not part.get("en_name", "").strip():
        errors.append("英語名は必須です")
    if not part.get("section"):
        errors.append("セクションは必須です")
    if not part.get("uom"):
        errors.append("単位は必須です")

    # cn_names重複チェック
    existing_names = set()
    for i, p in enumerate(st.session_state.parts_data):
        if exclude_index is not None and i == exclude_index:
            continue
        existing_names.update(p.get("cn_names", []))

    cn_names = part.get("cn_names", [])
    duplicates = set(cn_names) & existing_names
    if duplicates:
        errors.append(f"中国語名が重複しています: {', '.join(duplicates)}")

    return errors


def render_part_form(part: dict, key_prefix: str, is_edit: bool = False) -> dict:
    """部品編集フォームを描画"""
    col1, col2 = st.columns(2)

    with col1:
        # 中国語名（複数行入力）
        cn_names_str = "\n".join(part.get("cn_names", []))
        cn_names_input = st.text_area(
            "中国語名（1行に1つ）",
            value=cn_names_str,
            key=f"{key_prefix}_cn_names",
            placeholder="例:\n鞋頭\n鞋头（別の表記）",
            help="同じ部品の表記揺れを複数登録できます",
            height=100
        )
        cn_names = [n.strip() for n in cn_names_input.split("\n") if n.strip()]

        # 英語名
        en_name = st.text_input(
            "英語名 *",
            value=part.get("en_name", ""),
            key=f"{key_prefix}_en_name",
            placeholder="例: TOE CAP",
            help="部品の英語名"
        )

    with col2:
        # セクション（ドロップダウン）
        section_index = SECTIONS.index(part.get("section", "UPPER")) if part.get("section") in SECTIONS else 0
        section = st.selectbox(
            "セクション *",
            options=SECTIONS,
            index=section_index,
            key=f"{key_prefix}_section",
            help="UPPER: 甲部品, BOTTOM: 底部品, SUNDRIES: 付属品"
        )

        # 単位（ドロップダウン）
        uom_index = UOMS.index(part.get("uom", "Y")) if part.get("uom") in UOMS else 0
        uom = st.selectbox(
            "単位 *",
            options=UOMS,
            index=uom_index,
            key=f"{key_prefix}_uom",
            help="Y: ヤード, PCS: 個, PRS: ペア, SET: セット, ROLL: ロール"
        )

    # 戻り値を構築
    return {
        "cn_names": cn_names,
        "en_name": en_name.strip(),
        "section": section,
        "uom": uom
    }


def main():
    st.set_page_config(
        page_title="部位名管理",
        page_icon="",
        layout="wide"
    )

    init_session_state()

    st.title("部位名管理")
    st.markdown("設定ファイル(parts_master.json) を編集できます")

    # 未保存変更の警告
    if has_unsaved_changes():
        st.warning("未保存の変更があります。「保存」ボタンをクリックして保存してください。")

    # アクションボタン
    col1, col2, col3, col4 = st.columns([1, 1, 1, 3])
    with col1:
        if st.button("新規追加", type="primary", use_container_width=True):
            st.session_state.show_add_form = True
            st.session_state.edit_index = None
    with col2:
        if st.button("保存", use_container_width=True, disabled=not has_unsaved_changes()):
            save_parts()
    with col3:
        if st.button("再読み込み", use_container_width=True):
            reload_parts()
            st.rerun()

    st.divider()

    # 新規追加フォーム
    if st.session_state.show_add_form:
        st.subheader("新規部品を追加")
        new_part = render_part_form({}, "add")

        col1, col2 = st.columns([1, 5])
        with col1:
            if st.button("追加", type="primary"):
                errors = validate_part(new_part)
                if errors:
                    for err in errors:
                        st.error(err)
                else:
                    st.session_state.parts_data.append(new_part)
                    st.session_state.show_add_form = False
                    st.success("部品を追加しました")
                    st.rerun()
        with col2:
            if st.button("キャンセル"):
                st.session_state.show_add_form = False
                st.rerun()

        st.divider()

    # フィルタ
    st.subheader("部品一覧")
    filter_col1, filter_col2 = st.columns([2, 1])
    with filter_col1:
        search_text = st.text_input(
            "検索",
            placeholder="部品名で検索...",
            key="search_text"
        )
    with filter_col2:
        filter_section = st.selectbox(
            "セクション絞り込み",
            options=["ALL"] + SECTIONS,
            key="filter_section"
        )

    # フィルタリング
    filtered_parts = []
    for i, part in enumerate(st.session_state.parts_data):
        # セクションフィルタ
        if filter_section != "ALL" and part.get("section") != filter_section:
            continue
        # 検索フィルタ
        if search_text:
            search_lower = search_text.lower()
            cn_match = any(search_lower in cn.lower() for cn in part.get("cn_names", []))
            en_match = search_lower in part.get("en_name", "").lower()
            if not (cn_match or en_match):
                continue
        filtered_parts.append((i, part))

    st.caption(f"{len(filtered_parts)} 件表示 / 全 {len(st.session_state.parts_data)} 件")

    # 部品一覧
    for idx, part in filtered_parts:
        is_editing = st.session_state.edit_index == idx
        is_deleting = st.session_state.delete_confirm == idx

        with st.container():
            if is_editing:
                # 編集モード
                st.markdown(f"**編集中: {part.get('en_name', '')}**")
                edited_part = render_part_form(part, f"edit_{idx}", is_edit=True)

                col1, col2, col3 = st.columns([1, 1, 4])
                with col1:
                    if st.button("更新", key=f"update_{idx}", type="primary"):
                        errors = validate_part(edited_part, exclude_index=idx)
                        if errors:
                            for err in errors:
                                st.error(err)
                        else:
                            st.session_state.parts_data[idx] = edited_part
                            st.session_state.edit_index = None
                            st.success("更新しました")
                            st.rerun()
                with col2:
                    if st.button("キャンセル", key=f"cancel_{idx}"):
                        st.session_state.edit_index = None
                        st.rerun()

            elif is_deleting:
                # 削除確認モード
                st.error(f"「{part.get('en_name', '')}」を削除しますか？")
                col1, col2, col3 = st.columns([1, 1, 4])
                with col1:
                    if st.button("削除する", key=f"confirm_delete_{idx}", type="primary"):
                        st.session_state.parts_data.pop(idx)
                        st.session_state.delete_confirm = None
                        st.success("削除しました")
                        st.rerun()
                with col2:
                    if st.button("キャンセル", key=f"cancel_delete_{idx}"):
                        st.session_state.delete_confirm = None
                        st.rerun()

            else:
                # 表示モード
                col1, col2, col3, col4, col5 = st.columns([2, 3, 1, 1, 1])
                with col1:
                    cn_display = ", ".join(part.get("cn_names", [])) or "(なし)"
                    st.text(cn_display[:30] + "..." if len(cn_display) > 30 else cn_display)
                with col2:
                    st.text(part.get("en_name", ""))
                with col3:
                    st.text(part.get("section", ""))
                with col4:
                    st.text(part.get("uom", ""))
                with col5:
                    btn_col1, btn_col2 = st.columns(2)
                    with btn_col1:
                        if st.button("編集", key=f"edit_btn_{idx}"):
                            st.session_state.edit_index = idx
                            st.session_state.delete_confirm = None
                            st.rerun()
                    with btn_col2:
                        if st.button("削除", key=f"delete_btn_{idx}"):
                            st.session_state.delete_confirm = idx
                            st.session_state.edit_index = None
                            st.rerun()

            st.divider()

    # フッター
    st.caption("Factory Spec Converter - 部位名管理")


if __name__ == "__main__":
    main()
