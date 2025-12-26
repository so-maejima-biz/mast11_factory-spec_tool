"""
extract_mizuno_master.py
========================
mizuno_format修正.xlsx から Parts Master（部品マスタ）を抽出する。

抽出対象:
- 部品名（英語）
- 並び順
- UOM（単位）
- セクション（UPPER/BOTTOM/SUNDRIES）
- テンプレート行番号
"""

import json
import re
from pathlib import Path
from typing import Any

import openpyxl


def find_section_anchors(ws) -> dict[str, int]:
    """
    セクションのアンカー行を検出する。

    Returns:
        {"UPPER": row, "BOTTOM": row, "SUNDRIES": row}
    """
    anchors = {}

    for row_num in range(1, ws.max_row + 1):
        cell_a = ws.cell(row=row_num, column=1).value
        cell_b = ws.cell(row=row_num, column=2).value

        if cell_a == "A" and cell_b == "UPPER":
            anchors["UPPER"] = row_num
        elif cell_a == "B" and cell_b == "BOTTOM":
            anchors["BOTTOM"] = row_num
        elif cell_a == "C" and cell_b == "SUNDRIES":
            anchors["SUNDRIES"] = row_num

    return anchors


def extract_parts_from_section(
    ws,
    section_name: str,
    start_row: int,
    end_row: int
) -> list[dict[str, Any]]:
    """
    指定セクションから部品情報を抽出する。

    Args:
        ws: ワークシート
        section_name: セクション名（UPPER/BOTTOM/SUNDRIES）
        start_row: 開始行
        end_row: 終了行（この行は含まない）

    Returns:
        部品情報のリスト
    """
    parts = []

    for row_num in range(start_row + 1, end_row):
        cell_a = ws.cell(row=row_num, column=1).value
        cell_b = ws.cell(row=row_num, column=2).value

        # 数値（部品番号）がある行のみ処理
        if cell_a is None:
            continue

        try:
            order = int(cell_a)
        except (ValueError, TypeError):
            continue

        if cell_b is None or str(cell_b).strip() == "":
            continue

        en_name = str(cell_b).strip()

        # UOM取得（列10）
        uom = ws.cell(row=row_num, column=10).value
        if uom:
            uom = str(uom).strip()
        else:
            uom = "Y"  # デフォルト

        parts.append({
            "section": section_name,
            "order": order,
            "en_name": en_name,
            "uom": uom,
            "row_in_template": row_num
        })

    return parts


def build_cn_en_mapping(parts_list: list[dict], factory_spec_parts: list[dict] = None, config_dir: Path = None) -> dict[str, str]:
    """
    中国語-英語の部品名マッピング辞書を構築する。

    このマッピングは factory_spec から抽出した中国語名と
    mizuno_format の英語名を対応付けるために使用する。

    config_dir が指定されていれば config/cn_en_mapping.json を使用。
    """
    # config/ から読み込み
    if config_dir:
        config_path = Path(config_dir) / "cn_en_mapping.json"
        if config_path.exists():
            with open(config_path, encoding="utf-8") as f:
                mapping = json.load(f)
                # _comment キーを除去
                mapping.pop("_comment", None)
                return mapping

    # フォールバック: ハードコード（後方互換）
    cn_en_mapping = {
        # UPPER
        "鞋頭": "TOE CAP",
        "挡泥片外": "MUDGUARD (OUT)",
        "挡泥片内": "MUDGUARD (IN)",
        "後上片": "BACK STAY",
        "中眼套": "EYESTAY (MIDDLE)",
        "后眼套": "EYESTAY (BACK)",
        "眼套": "EYESTAY (FRONT)",
        "鞋頭鉓内": "TOE CAP DECORATION (IN)",
        "鞋頭鉓外": "TOE CAP DECORATION (OUT)",
        "后套内": "OUTSIDE COUNTER-1 (IN)",
        "后套外": "OUTSIDE COUNTER-1 (OUT)",
        "鞋面鉓内": "VAMP DECORATION (IN)",
        "鞋面鉓外": "VAMP DECORATION (OUT)",
        "眼套鉓": "EYESTAY DECORATION",
        "后套鉓": "OUTSIDE COUNTER-2",
        "鞋身饰": "RB LINE",
        "鞋面": "VAMP&QUARTER",
        "舌面": "TONGUE",
        "眼套补强": "EYESTAY DOUBLER",
        "鞋身鉓补强": "RB LINE REINFORCEMENT",
        "领口补强内": "COLLAR REINFORCEMENT (IN)",
        "领口补强外": "COLLAR REINFORCEMENT (OUT)",
        "鞋舌织标": "TONGUE LABLE",
        "舌裡": "TONGUE LINING",
        "后里": "PADDING",
        "前里": "VAMP LINING",
        "防水條": "SEAM REINFORCEMENT",
        "舌穿带": "SHOE LACE HOLDER",
        "鞋帶": "SHOE LACE",
        "前襯": "TOE PUFF",
        "挡泥片补强": "MUDGUARD REINFORCEMENT",
        "后襯": "COUNTER",
        "滾口棉": "COLLAR PAD",
        "鞋面車線": "SEWING THREAD",

        # BOTTOM
        "中底": "MIDSOLE",
        "中底 ": "MIDSOLE",
        "中底填腹": "WAVE EVA",
        "大底": "OUTSOLE",
        "鞋墊": "SOCK",
        "鞋墊商標": "SOCK MARK",
        "中底布": "INSOLE",
        "鞋墊腳跟裡": "PREVENTS SOCK FROM FLOATING",

        # SUNDRIES
        "產地標": "ITEM LABEL",
    }

    return cn_en_mapping


def build_color_mapping(config_dir: Path = None) -> dict[str, dict[str, str]]:
    """
    中国語色名から英語色名へのマッピング辞書を構築する。

    config_dir が指定されていれば config/color_mapping.json を使用。
    """
    # config/ から読み込み
    if config_dir:
        config_path = Path(config_dir) / "color_mapping.json"
        if config_path.exists():
            with open(config_path, encoding="utf-8") as f:
                mapping = json.load(f)
                # _comment キーを除去
                mapping.pop("_comment", None)
                return mapping

    # フォールバック: ハードコード（後方互換）
    return {
        "黑": {"en": "BLACK", "color_no": "−"},
        "白": {"en": "WHITE", "color_no": "−"},
        "灰": {"en": "GRAY", "color_no": "−"},
        "浓银": {"en": "DARK SILVER", "color_no": "−"},
        "银": {"en": "SILVER", "color_no": "−"},
        "透明": {"en": "TRANSPARENT", "color_no": "−"},
        "配面色": {"en": "COLOR MATCH", "color_no": "−"},
        "蓝": {"en": "BLUE", "color_no": "−"},
        "浅青": {"en": "PALE BLUE", "color_no": "−"},
    }


def extract_parts_master(mizuno_file: str | Path, config_dir: str | Path = None) -> dict[str, Any]:
    """
    mizuno_format修正.xlsx から Parts Master を抽出する。

    Args:
        mizuno_file: mizuno_format修正.xlsx のパス
        config_dir: config/ ディレクトリのパス（マッピング辞書の読み込み元）

    Returns:
        Parts Master 辞書
    """
    config_dir = Path(config_dir) if config_dir else None

    wb = openpyxl.load_workbook(mizuno_file, data_only=True)

    # 最初のシートを使用（全シート同じ構造のため）
    ws = wb[wb.sheetnames[0]]

    # セクションアンカー検出
    anchors = find_section_anchors(ws)

    if not anchors:
        raise ValueError("セクションアンカー（UPPER/BOTTOM/SUNDRIES）が見つかりません")

    all_parts = []

    # UPPER セクション
    if "UPPER" in anchors:
        upper_end = anchors.get("BOTTOM", ws.max_row + 1)
        parts = extract_parts_from_section(ws, "UPPER", anchors["UPPER"], upper_end)
        all_parts.extend(parts)

    # BOTTOM セクション
    if "BOTTOM" in anchors:
        bottom_end = anchors.get("SUNDRIES", ws.max_row + 1)
        parts = extract_parts_from_section(ws, "BOTTOM", anchors["BOTTOM"], bottom_end)
        all_parts.extend(parts)

    # SUNDRIES セクション
    if "SUNDRIES" in anchors:
        parts = extract_parts_from_section(ws, "SUNDRIES", anchors["SUNDRIES"], ws.max_row + 1)
        all_parts.extend(parts)

    # CN-EN マッピング構築（config/ を優先）
    cn_en_mapping = build_cn_en_mapping(all_parts, config_dir=config_dir)

    # 色マッピング構築（config/ を優先）
    color_mapping = build_color_mapping(config_dir=config_dir)

    # メタデータ抽出（固定値）
    metadata_template = extract_metadata_template(ws)

    wb.close()

    return {
        "parts_master": all_parts,
        "cn_en_mapping": cn_en_mapping,
        "color_mapping": color_mapping,
        "metadata_template": metadata_template,
        "section_anchors": anchors
    }


def extract_metadata_template(ws) -> dict[str, Any]:
    """
    ヘッダ部分の固定メタデータを抽出する。
    """
    metadata = {}

    # ラベルベースで検出
    for row_num in range(1, 10):
        for col_num in range(1, 12):
            cell = ws.cell(row=row_num, column=col_num)
            val = cell.value

            if val == "SEASON":
                metadata["season_row"] = row_num
                metadata["season_col"] = col_num + 2  # 値は2列右
            elif val == "CATEGORY":
                metadata["category_row"] = row_num
                metadata["category_col"] = col_num + 1
            elif val == "SAMPLE SIZE":
                metadata["sample_size_row"] = row_num
                metadata["sample_size_col"] = col_num + 1
            elif val == "CUSTOMER":
                metadata["customer_row"] = row_num
                metadata["customer_col"] = col_num + 2
            elif val == "NICKNAME":
                metadata["nickname_row"] = row_num
                metadata["nickname_col"] = col_num + 1
            elif val == "SIZE RANGE":
                metadata["size_range_row"] = row_num
                metadata["size_range_col"] = col_num + 1
            elif val == "PLAN NO.":
                metadata["plan_no_row"] = row_num
                metadata["plan_no_col"] = col_num + 1
            elif val == "COUNTRY":
                metadata["country_row"] = row_num
                metadata["country_col"] = col_num + 2
            elif val == "GENDER":
                metadata["gender_row"] = row_num
                metadata["gender_col"] = col_num + 1
            elif val == "FACTORY":
                metadata["factory_row"] = row_num
                metadata["factory_col"] = col_num + 2
            elif val == "ITEM NO.":
                metadata["item_no_row"] = row_num
                metadata["item_no_col"] = col_num + 1
            elif val == "LAST":
                metadata["last_row"] = row_num
                metadata["last_col"] = col_num + 1

    return metadata


def save_parts_master(master: dict[str, Any], output_dir: str | Path):
    """
    Parts Master を JSON ファイルとして保存する。

    注意: cn_en_mapping.json と color_mapping.json は config/ で管理するため、
    outputs/ には parts_master.json のみ保存する。
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # parts_master.json（正解例から抽出した部品マスタ）
    parts_master_path = output_dir / "parts_master.json"
    with open(parts_master_path, "w", encoding="utf-8") as f:
        json.dump({
            "parts_master": master["parts_master"],
            "section_anchors": master["section_anchors"],
            "metadata_template": master["metadata_template"]
        }, f, ensure_ascii=False, indent=2)

    print(f"Parts Master saved to {output_dir}")
    print(f"  - parts_master.json: {len(master['parts_master'])} parts")
    print(f"  (マッピング辞書は config/ ディレクトリで管理)")


def main():
    """メイン処理"""
    import sys

    # デフォルトパス
    base_dir = Path(__file__).parent.parent
    mizuno_file = base_dir / "data" / "muzuno_format修正.xlsx"
    output_dir = base_dir / "outputs"
    config_dir = base_dir / "config"

    # コマンドライン引数があれば使用
    if len(sys.argv) > 1:
        mizuno_file = Path(sys.argv[1])
    if len(sys.argv) > 2:
        output_dir = Path(sys.argv[2])

    print(f"Extracting Parts Master from: {mizuno_file}")
    print(f"Config directory: {config_dir}")

    master = extract_parts_master(mizuno_file, config_dir=config_dir)
    save_parts_master(master, output_dir)

    # 抽出結果のサマリ表示
    print("\n=== Parts Master Summary ===")
    for section in ["UPPER", "BOTTOM", "SUNDRIES"]:
        parts = [p for p in master["parts_master"] if p["section"] == section]
        print(f"{section}: {len(parts)} parts")
        for p in parts[:3]:
            print(f"  {p['order']}. {p['en_name']} (UOM: {p['uom']})")
        if len(parts) > 3:
            print(f"  ... and {len(parts) - 3} more")


if __name__ == "__main__":
    main()
