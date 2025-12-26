"""
parse_factory_spec.py
=====================
factory_spec.xlsx（中国語工場仕様書）を解析し、
構造化データに変換する。

設計方針:
- 座標ベタ書き禁止
- ヘッダラベルをアンカーとして列位置を推定
- レイアウト変更に耐性を持つ
"""

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import openpyxl


@dataclass
class PartColor:
    """部品の色情報"""
    color: str  # 色名（中国語）
    color_no: str | None = None  # 色番号（TPG等）
    material: str | None = None  # この色に対応する材料


@dataclass
class Part:
    """部品情報"""
    no: int
    cn_name: str
    material: str  # デフォルト材料（後方互換用）
    supplier: str
    colors: dict[str, PartColor] = field(default_factory=dict)


@dataclass
class FactorySpec:
    """工場仕様書の構造化データ"""
    sample_no: str  # 樣品編號（例: F605）
    colors: list[str]  # 樣品顏色リスト（例: ["A001", "A002", ...]）
    sample_size: str  # 樣品SIZE
    last_no: str  # 楦頭編號
    eva_mold_no: str  # EVA模編號
    rb_mold_no: str  # RB模編號
    insole_mold_no: str  # 鞋墊模編號
    customer: str  # 客戶
    parts: list[Part] = field(default_factory=list)


class FactorySpecParser:
    """factory_spec.xlsx パーサー"""

    def __init__(self, file_path: str | Path):
        self.file_path = Path(file_path)
        self.wb = None
        self.ws = None

    def parse(self) -> FactorySpec:
        """
        factory_spec.xlsx を解析してFactorySpecを返す。
        """
        self.wb = openpyxl.load_workbook(self.file_path, data_only=True)

        # Sheet2 を使用（メインデータシート）
        sheet_name = "Sheet2" if "Sheet2" in self.wb.sheetnames else self.wb.sheetnames[0]
        self.ws = self.wb[sheet_name]

        # ヘッダ情報を検出・抽出
        metadata = self._extract_metadata()

        # 部品表を抽出
        parts = self._extract_parts(metadata["color_columns"])

        self.wb.close()

        return FactorySpec(
            sample_no=metadata.get("sample_no", ""),
            colors=metadata.get("colors", []),
            sample_size=metadata.get("sample_size", ""),
            last_no=metadata.get("last_no", ""),
            eva_mold_no=metadata.get("eva_mold_no", ""),
            rb_mold_no=metadata.get("rb_mold_no", ""),
            insole_mold_no=metadata.get("insole_mold_no", ""),
            customer=metadata.get("customer", ""),
            parts=parts
        )

    def _find_label_cell(self, label: str) -> tuple[int, int] | None:
        """
        指定ラベルを含むセルを検索する。

        Args:
            label: 検索するラベル文字列

        Returns:
            (row, column) または None
        """
        for row_num in range(1, min(self.ws.max_row + 1, 60)):
            for col_num in range(1, min(self.ws.max_column + 1, 20)):
                cell = self.ws.cell(row=row_num, column=col_num)
                val = cell.value
                if val and label in str(val).replace(" ", ""):
                    return (row_num, col_num)
        return None

    def _get_cell_value(self, row: int, col: int) -> str:
        """セル値を文字列として取得（改行を除去して連結）"""
        val = self.ws.cell(row=row, column=col).value
        if val is None:
            return ""
        # 改行を除去して連結（改行後のスペースも除去）
        text = str(val)
        # 改行 + 空白 + / の場合は / だけにする（継続行の色情報）
        text = re.sub(r'\n\s*/', '/', text)
        # 改行 + 空白 + 文字 の場合は直接連結
        text = re.sub(r'\n\s*', '', text)
        return text.strip()

    def _extract_metadata(self) -> dict[str, Any]:
        """
        ヘッダ部分からメタデータを抽出する。
        """
        metadata = {}

        # 樣品編號
        pos = self._find_label_cell("樣品編號")
        if pos:
            metadata["sample_no"] = self._get_cell_value(pos[0], pos[1] + 1)

        # 樣品顏色（複数）
        colors = []
        color_columns = {}
        pos = self._find_label_cell("樣品顏色")
        if pos:
            # 同じ行と次の行から色コードを収集
            for row_offset in [0, 1]:
                for col_offset in range(1, 6):
                    val = self._get_cell_value(pos[0] + row_offset, pos[1] + col_offset)
                    if val and re.match(r"[A-Z]\d{3}", val):
                        colors.append(val)

        # ヘッダ行から色の列位置を特定（Row 1）
        for col_num in range(1, self.ws.max_column + 1):
            val = self._get_cell_value(1, col_num)
            if val and re.match(r"[A-Z]\d{3}", val):
                color_columns[val] = col_num
                if val not in colors:
                    colors.append(val)

        metadata["colors"] = sorted(set(colors))
        metadata["color_columns"] = color_columns

        # 樣品SIZE
        pos = self._find_label_cell("樣品SIZE")
        if pos:
            metadata["sample_size"] = self._get_cell_value(pos[0], pos[1] + 1)

        # 楦頭編號
        pos = self._find_label_cell("楦頭編號")
        if pos:
            metadata["last_no"] = self._get_cell_value(pos[0], pos[1] + 1)

        # EVA模編號
        pos = self._find_label_cell("EVA模編號")
        if pos:
            metadata["eva_mold_no"] = self._get_cell_value(pos[0], pos[1] + 1)

        # RB模編號
        pos = self._find_label_cell("RB模編號")
        if pos:
            metadata["rb_mold_no"] = self._get_cell_value(pos[0], pos[1] + 1)

        # 鞋墊模編號
        pos = self._find_label_cell("鞋墊模編號")
        if pos:
            metadata["insole_mold_no"] = self._get_cell_value(pos[0], pos[1] + 1)

        # 客戶
        pos = self._find_label_cell("客戶")
        if pos:
            metadata["customer"] = self._get_cell_value(pos[0], pos[1] + 1)

        return metadata

    def _extract_parts(self, color_columns: dict[str, int]) -> list[Part]:
        """
        部品表を抽出する。

        factory_spec.xlsx の構造:
        - Row 1: ヘッダ (NO, 中文名称, 材料, A001-A006, 廠商)
        - Row 2以降: 部品データ
        """
        parts = []

        # ヘッダ行を検出（"NO" がある行）
        header_row = None
        no_col = None
        cn_name_col = None
        material_col = None
        supplier_col = None

        for row_num in range(1, min(self.ws.max_row + 1, 5)):
            for col_num in range(1, self.ws.max_column + 1):
                val = self._get_cell_value(row_num, col_num)
                if val == "NO":
                    no_col = col_num
                    header_row = row_num

        # ヘッダ行が見つかったら、同じ行の他のカラムを検出
        if header_row and no_col:
            for col_num in range(1, self.ws.max_column + 1):
                val = self._get_cell_value(header_row, col_num)
                if "中文名称" in val:
                    cn_name_col = col_num
                elif "材" in val and ("料" in val or "規" in val):
                    material_col = col_num
                elif "廠商" in val:
                    supplier_col = col_num

        if header_row is None or no_col is None:
            print("WARNING: 部品表ヘッダが見つかりません")
            return parts

        # ヘッダ位置情報（デバッグ用にコメントアウト）
        # print(f"Header at row {header_row}, NO={no_col}, CN={cn_name_col}, Material={material_col}")

        # 部品データを抽出
        # 新しいロジック: 各行で色情報がある場合のみ、その色に材料を関連付ける
        current_part = None

        for row_num in range(header_row + 1, self.ws.max_row + 1):
            no_val = self._get_cell_value(row_num, no_col)
            cn_name = self._get_cell_value(row_num, cn_name_col) if cn_name_col else ""
            material = self._get_cell_value(row_num, material_col) if material_col else ""
            supplier = self._get_cell_value(row_num, supplier_col) if supplier_col else ""

            # NO が数値の場合、新しい部品の開始
            try:
                part_no = int(no_val)

                # 前の部品を保存
                if current_part is not None:
                    parts.append(current_part)

                # 新しい部品を開始
                current_part = Part(
                    no=part_no,
                    cn_name=cn_name,
                    material=material,  # デフォルト材料
                    supplier=supplier,
                    colors={}
                )

                # 色情報を抽出（この行の材料と紐付け）
                for color_code, col_idx in color_columns.items():
                    color_val = self._get_cell_value(row_num, col_idx)
                    if color_val:
                        # この色にはこの行の材料が対応
                        color_no = None
                        if re.search(r"\d{2}-\d{4}", color_val):
                            color_no = color_val
                        current_part.colors[color_code] = PartColor(
                            color=color_val,
                            color_no=color_no,
                            material=material  # この行の材料を紐付け
                        )

            except (ValueError, TypeError):
                # 継続行（同じ部品の別材料・別色情報）
                if current_part is not None:
                    # この行に色情報がある場合、連結または新規追加
                    for color_code, col_idx in color_columns.items():
                        color_val = self._get_cell_value(row_num, col_idx)
                        if color_val:
                            color_no = None
                            if re.search(r"\d{2}-\d{4}", color_val):
                                color_no = color_val

                            if color_code in current_part.colors:
                                # 既存の色情報に連結
                                existing = current_part.colors[color_code]
                                existing.color = existing.color + "+" + color_val
                                # color_noも連結（両方ある場合）
                                if color_no:
                                    if existing.color_no:
                                        existing.color_no = existing.color_no + "+" + color_no
                                    else:
                                        existing.color_no = color_no
                            else:
                                # 新規追加
                                current_part.colors[color_code] = PartColor(
                                    color=color_val,
                                    color_no=color_no,
                                    material=material  # この行の材料を紐付け
                                )

        # 最後の部品を保存
        if current_part is not None:
            parts.append(current_part)

        return parts


def parse_factory_spec(file_path: str | Path) -> FactorySpec:
    """
    factory_spec.xlsx を解析する便利関数。
    """
    parser = FactorySpecParser(file_path)
    return parser.parse()


def factory_spec_to_dict(spec: FactorySpec) -> dict[str, Any]:
    """
    FactorySpec を辞書形式に変換する。
    """
    return {
        "metadata": {
            "sample_no": spec.sample_no,
            "colors": spec.colors,
            "sample_size": spec.sample_size,
            "last_no": spec.last_no,
            "eva_mold_no": spec.eva_mold_no,
            "rb_mold_no": spec.rb_mold_no,
            "insole_mold_no": spec.insole_mold_no,
            "customer": spec.customer
        },
        "parts": [
            {
                "no": p.no,
                "cn_name": p.cn_name,
                "material": p.material,
                "supplier": p.supplier,
                "colors": {
                    code: {"color": c.color, "color_no": c.color_no}
                    for code, c in p.colors.items()
                }
            }
            for p in spec.parts
        ]
    }


def main():
    """メイン処理"""
    import json
    import sys

    base_dir = Path(__file__).parent.parent
    factory_file = base_dir / "data" / "factory_spec.xlsx"

    if len(sys.argv) > 1:
        factory_file = Path(sys.argv[1])

    print(f"Parsing factory spec: {factory_file}")

    spec = parse_factory_spec(factory_file)

    print(f"\n=== Metadata ===")
    print(f"Sample No: {spec.sample_no}")
    print(f"Colors: {spec.colors}")
    print(f"Sample Size: {spec.sample_size}")
    print(f"Last No: {spec.last_no}")
    print(f"EVA Mold No: {spec.eva_mold_no}")
    print(f"RB Mold No: {spec.rb_mold_no}")
    print(f"Insole Mold No: {spec.insole_mold_no}")
    print(f"Customer: {spec.customer}")

    print(f"\n=== Parts ({len(spec.parts)} items) ===")
    for p in spec.parts[:5]:
        print(f"{p.no}. {p.cn_name}")
        print(f"   Material: {p.material[:50]}...")
        print(f"   Supplier: {p.supplier}")
        print(f"   Colors: {list(p.colors.keys())}")

    if len(spec.parts) > 5:
        print(f"... and {len(spec.parts) - 5} more parts")

    # JSONとして出力（デバッグ用）
    output_path = base_dir / "outputs" / "parsed_factory_spec.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(factory_spec_to_dict(spec), f, ensure_ascii=False, indent=2)

    print(f"\nParsed data saved to: {output_path}")


if __name__ == "__main__":
    main()
