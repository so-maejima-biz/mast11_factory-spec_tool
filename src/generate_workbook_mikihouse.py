"""
generate_workbook_mikihouse.py
==============================
Mikihouse向け出力フォーマットを生成する。

出力構造:
- A1: "MAST11 Co.,Ltd."
- F1: 識別子 (例: "M004-01")
- A2: "SPEC OF PARTS"
- Row 3: ヘッダー (B: PARTS, D: MATERIAL, E/F: 色名)
- Row 4+: データ行

特徴:
- セクションマーカーなし
- 全部品を連番で出力
- 色はヘッダーに色名、データは値をそのまま出力
"""

from dataclasses import dataclass, field
from pathlib import Path
import re

import openpyxl
from openpyxl.styles import Font

from build_dictionary import PartsMatcher
from config_loader import ConfigLoader


@dataclass
class MikihouseInputData:
    """Mikihouse INPUTファイルから抽出したデータ"""
    sample_no: str = ""
    colors: list = field(default_factory=list)  # 色名リスト（例: ["灰绿15", "米粉31"]）
    color_columns: dict = field(default_factory=dict)  # {色名: 列番号}
    parts: list = field(default_factory=list)  # 部品リスト


@dataclass
class MikihousePartData:
    """Mikihouse用部品データ"""
    no: int
    cn_name: str
    material: str
    supplier: str
    color_values: dict = field(default_factory=dict)  # {色名: 色値}


@dataclass
class MikihouseGenerationConfig:
    """Mikihouse生成設定"""
    fuzzy_threshold: float = 80.0


class MikihouseInputParser:
    """Mikihouse INPUTファイルパーサー"""

    def __init__(self, file_path: str | Path):
        self.file_path = Path(file_path)

    def parse(self) -> MikihouseInputData:
        """INPUTファイルをパースしてMikihouseInputDataを返す"""
        wb = openpyxl.load_workbook(self.file_path, data_only=True)
        ws = wb.active

        data = MikihouseInputData()

        # ヘッダー行（Row 1）から色列を検出
        # I1, J1 などに色名が入っている
        color_cols = []
        for col_idx in range(1, ws.max_column + 1):
            val = ws.cell(row=1, column=col_idx).value
            if val and isinstance(val, str):
                # NO, 中文名称, 越文名称, 材料及規格, 廠商 以外の列が色列
                if val not in ["NO", "中文名称", "越文名称", "廠商"] and "材" not in val and "規" not in val:
                    # 色名として追加
                    color_name = str(val).strip()
                    if color_name and not color_name.startswith("誠"):
                        color_cols.append((col_idx, color_name))

        # 最後の2列が色列（I, J列）
        # ヘッダー構造: E=NO, F=中文名称, G=越文名称, H=材料, I=色1, J=色2, K=廠商
        # 色列を特定: 廠商の前の列
        supplier_col = None
        for col_idx in range(1, ws.max_column + 1):
            val = ws.cell(row=1, column=col_idx).value
            if val and "廠" in str(val):
                supplier_col = col_idx
                break

        if supplier_col and supplier_col > 2:
            # 廠商列の前の2列が色列
            for col_idx in range(supplier_col - 2, supplier_col):
                val = ws.cell(row=1, column=col_idx).value
                if val:
                    color_name = str(val).strip()
                    data.colors.append(color_name)
                    data.color_columns[color_name] = col_idx

        # 樣品編號を取得
        for row_idx in range(1, 15):
            for col_idx in range(1, 6):
                val = ws.cell(row=row_idx, column=col_idx).value
                if val and "樣品編號" in str(val):
                    data.sample_no = str(ws.cell(row=row_idx, column=col_idx + 1).value or "")
                    break

        # 部品データを抽出
        # NO列, 中文名称列, 材料列, 色列, 廠商列を特定
        no_col = None
        name_col = None
        material_col = None

        for col_idx in range(1, ws.max_column + 1):
            val = ws.cell(row=1, column=col_idx).value
            if val:
                val_str = str(val).strip()
                if val_str == "NO":
                    no_col = col_idx
                elif "中文" in val_str:  # "中文名称" のみマッチ（越文名称は除外）
                    name_col = col_idx
                elif "材" in val_str:
                    material_col = col_idx

        if not all([no_col, name_col, material_col]):
            # デフォルト位置（E, F, H）
            no_col = no_col or 5  # E列
            name_col = name_col or 6  # F列
            material_col = material_col or 8  # H列
            supplier_col = supplier_col or 11  # K列

        # データ行を読み取り（Row 2から）
        last_part_no = 0
        last_cn_name = ""
        for row_idx in range(2, ws.max_row + 1):
            no_val = ws.cell(row=row_idx, column=no_col).value
            material = str(ws.cell(row=row_idx, column=material_col).value or "").strip()

            # NO値がない場合の処理
            if no_val is None:
                # 材料がある場合は継続行として処理（NOなし、前の部品名を継承）
                if material:
                    part_no = None  # NOなし
                    cn_name = last_cn_name  # 前の部品名を継承
                else:
                    continue
            else:
                try:
                    part_no = int(no_val)
                    last_part_no = part_no
                except (ValueError, TypeError):
                    continue
                cn_name = str(ws.cell(row=row_idx, column=name_col).value or "").strip()
                last_cn_name = cn_name

            supplier = str(ws.cell(row=row_idx, column=supplier_col).value or "").strip() if supplier_col else ""

            # 色値を取得
            color_values = {}
            for color_name, col_idx in data.color_columns.items():
                color_val = ws.cell(row=row_idx, column=col_idx).value
                if color_val:
                    color_values[color_name] = str(color_val).strip()

            data.parts.append(MikihousePartData(
                no=part_no,
                cn_name=cn_name,
                material=material,
                supplier=supplier,
                color_values=color_values
            ))

        wb.close()
        return data


class MikihouseWorkbookGenerator:
    """Mikihouse向けExcelワークブック生成器"""

    def __init__(
        self,
        output_dir: str | Path,
        config_dir: str | Path = None,
        config: MikihouseGenerationConfig = None
    ):
        self.output_dir = Path(output_dir)
        self.config_dir = Path(config_dir) if config_dir else Path(__file__).parent.parent / "config"
        self.config = config or MikihouseGenerationConfig()

        # 出力ディレクトリ作成
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # ConfigLoader を使用して設定を読み込む
        self.config_loader = ConfigLoader(self.config_dir)
        self.cn_en_mapping = self.config_loader.load_cn_en_mapping()
        self.parts_master = self.config_loader.load_parts_master()
        self.color_mapping = self.config_loader.load_color_mapping()

        # マッチャー作成
        self.matcher = PartsMatcher(
            cn_en_mapping=self.cn_en_mapping,
            parts_master=self.parts_master,
            fuzzy_threshold=self.config.fuzzy_threshold
        )

        # 未知部品リスト
        self.unknown_parts = []

    def _translate_part_name(self, cn_name: str) -> str:
        """中国語部品名を英語に変換"""
        if not cn_name:
            return "UNKNOWN"

        # マッチャーで検索
        result = self.matcher.match(cn_name)

        if result and result.confidence >= 0.6 and result.match_type != "unknown":
            return result.en_name
        else:
            # 未知部品として記録
            self.unknown_parts.append({
                "cn_name": cn_name,
                "match_result": result
            })
            return cn_name  # 変換できない場合は中国語のまま

    def _translate_color_header(self, color_name: str) -> str:
        """色名をヘッダー用に変換（例: 灰绿15 → BLUE  015）"""
        # 番号部分を抽出（末尾の数字）
        match = re.search(r'(\d+)$', color_name)
        if match:
            num = match.group(1).zfill(3)  # 3桁にパディング
            base_name = color_name[:match.start()]  # 数字以外の部分
        else:
            num = None
            base_name = color_name

        # color_mappingから英語名を取得
        if base_name in self.color_mapping:
            en_name = self.color_mapping[base_name].get("en", base_name)
        elif color_name in self.color_mapping:
            en_name = self.color_mapping[color_name].get("en", color_name)
        else:
            en_name = color_name

        # 番号がある場合は結合
        if num:
            return f"{en_name}  {num}"
        return en_name

    def _format_color_value(self, value: str) -> str:
        """色値をフォーマット（420C→420 C, 全角括弧→半角, 色名翻訳）"""
        if not value:
            return value

        # 「参图XXX」パターンを「XXX」に変換（全角・半角括弧両対応）
        # 例: （参图小兔）→ 小兔
        value = re.sub(r'[（(]参图([^）)]+)[）)]', r'\1', value)

        # 全角括弧を半角に変換
        result = value.replace("（", " (").replace("）", ")")

        # +で区切られた部分ごとに処理
        parts = result.split("+")
        formatted_parts = []

        for part in parts:
            part = part.strip()
            if not part:
                continue

            # 色名を翻訳（白→WHITE等）
            part = self._translate_color_name_in_value(part)

            # 数字+C のパターンにスペースを追加（例: 420C → 420 C）
            part = re.sub(r'(\d)C(?=\s|\(|$)', r'\1 C', part)

            # 数字+TPG のパターンにスペースを追加（例: 11-0105TPG → 11-0105 TPG）
            part = re.sub(r'(\d)TPG(?=\s|\(|$)', r'\1 TPG', part)

            # 連続スペースを単一スペースに
            part = re.sub(r' +', ' ', part)

            formatted_parts.append(part.strip())

        # + で結合（前後にスペース）
        result = " + ".join(formatted_parts)

        return result.strip()

    def _translate_color_name_in_value(self, value: str) -> str:
        """色値内の色名を翻訳（白→WHITE等）"""
        # 完全一致チェック
        if value in self.color_mapping:
            return self.color_mapping[value].get("en", value)

        # 括弧前の部分のみを翻訳
        match = re.match(r'^([^(\s]+)(\s*\(.+\))?$', value)
        if match:
            color_part = match.group(1)
            rest = match.group(2) or ""
            if color_part in self.color_mapping:
                return self.color_mapping[color_part].get("en", color_part) + rest

        return value

    def _format_material(self, material: str) -> str:
        """材料をフォーマット（スペース調整、+の前後にスペース）"""
        if not material:
            return material

        # 「不可含二甲酸」などの注釈を除去（全角・半角括弧両対応）
        material = re.sub(r'[（(]不可含[^）)]*[）)]', '', material)

        # 「参图XXX」パターンを「XXX」に変換（全角・半角括弧両対応）
        # 例: （参图小兔）→ 小兔
        material = re.sub(r'[（(]参图([^）)]+)[）)]', r'　\1', material)

        # +で分割して各部分を処理
        parts = material.split("+")
        formatted_parts = []

        for part in parts:
            part = part.strip()
            if not part:
                continue

            # "54"*" や "62"*" などのプレフィックスを除去
            part = re.sub(r'^\d{2}"\*', '', part)

            # m/m → mm に変換
            part = part.replace("m/m", "mm")

            # 整数のみ+mm に小数点を追加（4mm → 4.0mm）
            # ただし 1.2mm のように既に小数点がある場合はそのまま
            def add_decimal_to_mm(match):
                num = match.group(1)
                if '.' in num:
                    return num + "mm"
                return f"{float(num):.1f}mm"
            part = re.sub(r'(\d+(?:\.\d+)?)mm\b', add_decimal_to_mm, part)

            # mm と次の文字の間にスペースを追加（4.0mmK329 → 4.0mm K329）
            part = re.sub(r'mm([A-Za-z])', r'mm \1', part)

            # 英数字と中国語文字の間にスペースを追加（例: JV-W0318三明治 → JV-W0318 三明治）
            part = re.sub(r'([A-Za-z0-9])([^\x00-\x7F])', r'\1 \2', part)

            # 連続スペースを単一スペースに
            part = re.sub(r' +', ' ', part)

            formatted_parts.append(part.strip())

        # + で結合（前後にスペース）
        result = " + ".join(formatted_parts)

        return result.strip()

    def generate(
        self,
        input_data: MikihouseInputData,
        identifier: str = "",
        output_filename: str = "mikihouse_generated.xlsx"
    ) -> Path:
        """
        Mikihouseフォーマットのワークブックを生成

        Args:
            input_data: パース済みINPUTデータ
            identifier: F1セルに入れる識別子（例: "M004-01"）
            output_filename: 出力ファイル名（デフォルト: mikihouse_generated.xlsx）

        Returns:
            生成されたファイルのパス
        """
        from openpyxl.styles import Border, Side, Alignment

        self.unknown_parts = []  # リセット

        # 新規ワークブック作成
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "01"

        # 共通フォント設定
        font_header = Font(name='ＭＳ Ｐゴシック', size=16)
        font_subheader = Font(name='ＭＳ Ｐゴシック', size=11)
        font_data = Font(name='ＭＳ Ｐゴシック', size=10)

        # 罫線スタイル
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

        # ヘッダー部分
        ws["A1"] = "MAST11 Co.,Ltd."
        ws["A1"].font = font_header

        ws["F1"] = identifier
        ws["F1"].font = font_header

        ws["A2"] = "SPEC OF PARTS"
        ws["A2"].font = font_subheader

        # セル結合（A2:C2 と B3:C3）
        ws.merge_cells('A2:C2')
        ws.merge_cells('B3:C3')

        # Row 2の罫線
        for col in range(1, 7):  # A-F
            cell = ws.cell(row=2, column=col)
            if col == 1:
                cell.border = Border(left=Side(style='thin'), top=Side(style='thin'), bottom=Side(style='thin'))
            elif col == 6:
                cell.border = Border(right=Side(style='thin'), top=Side(style='thin'), bottom=Side(style='thin'))
            else:
                cell.border = Border(top=Side(style='thin'), bottom=Side(style='thin'))

        # 列ヘッダー（Row 3）
        ws["B3"] = "PARTS"
        ws["B3"].font = font_data
        ws["D3"] = "MATERIAL"
        ws["D3"].font = font_data
        ws["D3"].border = thin_border

        # 色ヘッダー
        colors = input_data.colors[:2]  # 最大2色
        num_colors = len(colors)
        if num_colors > 0:
            ws["E3"] = self._translate_color_header(colors[0])
            ws["E3"].font = font_data
            ws["E3"].border = thin_border
        if num_colors > 1:
            ws["F3"] = self._translate_color_header(colors[1])
            ws["F3"].font = font_data
            ws["F3"].border = thin_border

        # Row 3 の A, B, C の罫線
        ws["A3"].border = Border(left=Side(style='thin'), right=Side(style='thin'), bottom=Side(style='thin'))
        ws["B3"].border = Border(left=Side(style='thin'), bottom=Side(style='thin'))
        ws["C3"].border = Border(right=Side(style='thin'), bottom=Side(style='thin'))

        # データ行の生成
        row_idx = 4
        last_data_row = 4 + len(input_data.parts) - 1

        for part in input_data.parts:
            # 英語名に変換
            en_name = self._translate_part_name(part.cn_name)

            # 番号
            cell_no = ws.cell(row=row_idx, column=1, value=part.no)
            cell_no.font = font_data
            cell_no.border = thin_border

            # PARTS
            cell_parts = ws.cell(row=row_idx, column=2, value=en_name)
            cell_parts.font = font_data
            cell_parts.border = Border(left=Side(style='thin'), top=Side(style='thin'), bottom=Side(style='thin'))

            # Column C（Mold No.用 - 空）
            cell_c = ws.cell(row=row_idx, column=3)
            cell_c.border = Border(right=Side(style='thin'), top=Side(style='thin'), bottom=Side(style='thin'))

            # MATERIAL（フォーマット処理）
            material = self._format_material(part.material)
            cell_mat = ws.cell(row=row_idx, column=4, value=material)
            cell_mat.font = font_data
            cell_mat.border = thin_border

            # 色情報（フォーマット処理）
            col_idx = 5
            for color_name in colors:
                color_value = part.color_values.get(color_name, "")
                formatted_value = self._format_color_value(color_value)
                cell_color = ws.cell(row=row_idx, column=col_idx, value=formatted_value)
                cell_color.font = font_data
                cell_color.border = thin_border
                col_idx += 1

            row_idx += 1

        # 列幅調整（正解データに準拠）
        ws.column_dimensions['A'].width = 4.375
        ws.column_dimensions['B'].width = 13.875
        ws.column_dimensions['C'].width = 8.5  # C列の幅（未定義だったので推定）
        ws.column_dimensions['D'].width = 55.875
        ws.column_dimensions['E'].width = 40.875
        ws.column_dimensions['F'].width = 40.875
        ws.column_dimensions['G'].width = 10.875

        # 行高さ調整
        ws.row_dimensions[1].height = 24.95
        for row in range(2, row_idx + 1):
            ws.row_dimensions[row].height = 15.0

        # 出力ファイル名
        output_path = self.output_dir / output_filename
        wb.save(output_path)
        wb.close()

        return output_path

    def get_unknown_parts(self) -> list:
        """未知部品リストを取得"""
        return self.unknown_parts


def generate_mikihouse_workbook(
    input_path: str | Path,
    output_dir: str | Path,
    config_dir: str | Path = None,
    identifier: str = "",
    output_filename: str = "mikihouse_generated.xlsx"
) -> tuple[Path, list]:
    """
    Mikihouseワークブック生成の便利関数

    Args:
        input_path: factory_spec.xlsx のパス
        output_dir: 出力ディレクトリ
        config_dir: 設定ディレクトリ
        identifier: F1セルの識別子
        output_filename: 出力ファイル名（デフォルト: mikihouse_generated.xlsx）

    Returns:
        (出力ファイルパス, 未知部品リスト)
    """
    # INPUTファイルをパース
    parser = MikihouseInputParser(input_path)
    input_data = parser.parse()

    # ジェネレータ作成
    generator = MikihouseWorkbookGenerator(
        output_dir=output_dir,
        config_dir=config_dir
    )

    # 生成
    output_path = generator.generate(
        input_data=input_data,
        identifier=identifier,
        output_filename=output_filename
    )

    return output_path, generator.get_unknown_parts()


def parse_mikihouse_input(input_path: str | Path) -> MikihouseInputData:
    """INPUTファイルをパースする便利関数"""
    parser = MikihouseInputParser(input_path)
    return parser.parse()


if __name__ == "__main__":
    # テスト実行
    import sys

    if len(sys.argv) < 2:
        print("Usage: python generate_workbook_mikihouse.py <input_path> [identifier]")
        sys.exit(1)

    input_path = sys.argv[1]
    identifier = sys.argv[2] if len(sys.argv) > 2 else "M000-00"

    project_dir = Path(__file__).parent.parent
    output_dir = project_dir / "outputs"
    config_dir = project_dir / "config"

    output_path, unknown_parts = generate_mikihouse_workbook(
        input_path=input_path,
        output_dir=output_dir,
        config_dir=config_dir,
        identifier=identifier
    )

    print(f"生成完了: {output_path}")
    if unknown_parts:
        print(f"未知部品: {len(unknown_parts)}件")
        for p in unknown_parts[:5]:
            print(f"  - {p['cn_name']}")
