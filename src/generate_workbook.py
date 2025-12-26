"""
generate_workbook.py
====================
sample_format.xlsx をベースに mizuno_generated.xlsx を生成する。

機能:
- 色ごとにシートを生成
- メタデータ埋め込み
- 部品情報埋め込み
- Mold No. 埋め込み
- シート名を {樣品編號}{樣品顏色} に設定
"""

import re
from copy import copy
from dataclasses import dataclass
from pathlib import Path

import openpyxl
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

from parse_factory_spec import FactorySpec, parse_factory_spec
from build_dictionary import PartsMatcher
from config_loader import ConfigLoader


@dataclass
class GenerationConfig:
    """生成設定"""
    use_llm: bool = False
    llm_confidence_threshold: float = 0.7
    fuzzy_threshold: float = 80.0


class WorkbookGenerator:
    """Excelワークブック生成器"""

    def __init__(
        self,
        template_path: str | Path,
        output_dir: str | Path,
        config_dir: str | Path = None,
        config: GenerationConfig = None
    ):
        self.template_path = Path(template_path)
        self.output_dir = Path(output_dir)
        self.config_dir = Path(config_dir) if config_dir else Path(template_path).parent.parent / "config"
        self.config = config or GenerationConfig()

        # 出力ディレクトリ作成
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # ConfigLoader を使用して設定を読み込む
        self.config_loader = ConfigLoader(self.config_dir)
        self.cn_en_mapping = self.config_loader.load_cn_en_mapping()
        self.parts_master = self.config_loader.load_parts_master()
        self.color_mapping = self.config_loader.load_color_mapping()
        self.tpg_codes = self.config_loader.load_tpg_codes()
        self.supplier_mapping = self.config_loader.load_supplier_mapping()
        self.metadata_template = self.config_loader.load_metadata_template()

        # マッチャー作成
        self.matcher = PartsMatcher(
            cn_en_mapping=self.cn_en_mapping,
            parts_master=self.parts_master,
            fuzzy_threshold=self.config.fuzzy_threshold,
            use_llm=self.config.use_llm,
            llm_confidence_threshold=self.config.llm_confidence_threshold
        )

        # 英語名 -> Parts Master 情報
        self.en_to_part = {p["en_name"]: p for p in self.parts_master}

    def _translate_color(self, cn_color: str) -> tuple[str, str]:
        """
        中国語色名を英語に変換する。

        Returns:
            (COLOR列用の色名, COLOR No.列用の値)
            - COLOR: 全て色名に変換（TPGコード→色名）
            - COLOR No.: 色名は英語に、コードはそのまま
        """
        if not cn_color:
            return ("−", "−")

        # 複合色（+区切り）を先に処理
        if "+" in cn_color:
            parts = [p.strip() for p in cn_color.split("+")]
            color_parts = []
            color_no_parts = []
            for part in parts:
                color_name, color_no = self._translate_color_part(part)
                color_parts.append(color_name)
                color_no_parts.append(color_no)
            return (" + ".join(color_parts), " + ".join(color_no_parts))

        # 複合色（/区切り）を先に処理
        if "/" in cn_color:
            parts = [p.strip() for p in cn_color.split("/")]
            color_parts = []
            color_no_parts = []
            for part in parts:
                color_name, color_no = self._translate_color_part(part)
                color_parts.append(color_name)
                color_no_parts.append(color_no)
            return ("/".join(color_parts), "/".join(color_no_parts))

        # 単一の色を処理
        return self._translate_color_part(cn_color)

    def _translate_color_part(self, cn_color: str) -> tuple[str, str]:
        """
        単一の色部分を変換する（/や+で分割されていない単位）。

        Returns:
            (COLOR列用の色名, COLOR No.列用の値)
            - COLOR: 色名に変換（TPGコード→tpg_codesで色名に）
            - COLOR No.: コードはそのまま、色名は英語に
        """
        if not cn_color:
            return ("−", "−")

        # TPGコードのみの場合 (例: 11-0602TCX)
        tpg_only_match = re.match(r"^(\d{2}-\d{4})\s*(TPG|TCX|TPX)?$", cn_color)
        if tpg_only_match:
            code_prefix = tpg_only_match.group(1)  # 11-0602
            if code_prefix in self.tpg_codes:
                color_name = self.tpg_codes[code_prefix]  # SNOW WHITE
                return (color_name, cn_color)  # COLOR=SNOW WHITE, COLOR No.=11-0602TCX
            return (cn_color, cn_color)  # 未登録ならそのまま

        # config/color_mapping.json から検索
        if cn_color in self.color_mapping:
            info = self.color_mapping[cn_color]
            en_name = info["en"]
            color_no = info.get("color_no")
            # color_noがnullまたは未設定の場合は「−」を返す
            return (en_name, color_no if color_no else "−")  # COLOR=BLACK, COLOR No.=−

        # Pantone C コード (例: 877C)
        pantone_match = re.search(r"(\d{3,4}\s*C)", cn_color)
        if pantone_match:
            color_no = pantone_match.group(1).strip()
            formatted = re.sub(r"(\d+)(C)", r"\1 \2", color_no)
            return ("SILVER", formatted)

        # 未知の色はそのまま返す（COLOR No.は「−」）
        return (cn_color, "−")

    def _guess_color_name_from_code(self, original: str, code: str) -> str:
        """TPGコードから色名を推測（config/tpg_codes.json を使用）

        戻り値の形式: "{COLOR_NAME} ({TPG_CODE} TPG)"
        例: "ASH (16-3802 TPG)"
        """
        code_prefix = code[:7] if len(code) >= 7 else code
        if code_prefix in self.tpg_codes:
            color_name = self.tpg_codes[code_prefix]
            return f"{color_name} ({code_prefix} TPG)"

        # 元の文字列に中国語色名があれば使用
        for cn, info in self.color_mapping.items():
            if cn in original:
                en_name = info["en"]
                return f"{en_name} ({code_prefix} TPG)"

        # マッチしない場合はコードのみ（TPG形式で）
        return f"{code_prefix} TPG"

    def _copy_cell_style(self, src_cell, dst_cell):
        """セルのスタイルをコピー"""
        if src_cell.has_style:
            dst_cell.font = copy(src_cell.font)
            dst_cell.border = copy(src_cell.border)
            dst_cell.fill = copy(src_cell.fill)
            dst_cell.number_format = src_cell.number_format
            dst_cell.protection = copy(src_cell.protection)
            dst_cell.alignment = copy(src_cell.alignment)

    def generate(
        self,
        factory_spec: FactorySpec,
        output_filename: str = "mizuno_generated.xlsx",
        metadata_overrides: dict = None
    ) -> tuple[str, list[dict]]:
        """
        mizuno_generated.xlsx を生成する。

        Args:
            factory_spec: 解析済みの工場仕様書
            output_filename: 出力ファイル名
            metadata_overrides: メタデータのオーバーライド値（UIから渡される）

        Returns:
            (出力パス, unknown_parts リスト)
        """
        # テンプレート読み込み
        template_wb = openpyxl.load_workbook(self.template_path)
        template_ws = template_wb.active

        # 新規ワークブック作成
        output_wb = openpyxl.Workbook()
        # デフォルトシートを削除
        output_wb.remove(output_wb.active)

        # 未知部品リスト
        all_unknown_parts = []

        # マッチング結果キャッシュ
        match_cache = {}

        # 部品のマッチングを事前に行う
        for part in factory_spec.parts:
            if part.cn_name not in match_cache:
                match_cache[part.cn_name] = self.matcher.match(part.cn_name)
                if match_cache[part.cn_name].match_type == "unknown":
                    all_unknown_parts.append({
                        "no": part.no,
                        "cn_name": part.cn_name,
                        "material": part.material,
                        "best_match": {
                            "en_name": match_cache[part.cn_name].en_name,
                            "confidence": match_cache[part.cn_name].confidence
                        }
                    })

        # 色ごとにシートを生成
        for color_code in factory_spec.colors:
            sheet_name = f"{factory_spec.sample_no}{color_code}"
            # Excelシート名に使用できない文字を除去/置換
            # 禁止文字: / \ ? * [ ] :
            for char in ['/', '\\', '?', '*', '[', ']', ':']:
                sheet_name = sheet_name.replace(char, '_')
            # シート名は31文字まで
            sheet_name = sheet_name[:31]

            # テンプレートをコピー
            new_ws = output_wb.create_sheet(title=sheet_name)
            self._copy_template(template_ws, new_ws)

            # メタデータ埋め込み
            self._fill_metadata(new_ws, factory_spec, color_code, metadata_overrides)

            # 部品情報埋め込み（未確定部品リストを取得）
            sheet_unknown_parts = self._fill_parts(new_ws, factory_spec, color_code, match_cache)

            # Mold No. 埋め込み
            self._fill_mold_numbers(new_ws, factory_spec)

            # 未確定部品セクションを追加
            if sheet_unknown_parts:
                self._add_unknown_parts_section(new_ws, sheet_unknown_parts, sheet_name)

        # 保存
        output_path = self.output_dir / output_filename
        output_wb.save(output_path)
        template_wb.close()

        print(f"Generated: {output_path}")
        print(f"Sheets: {len(factory_spec.colors)}")
        print(f"Unknown parts: {len(all_unknown_parts)}")

        return str(output_path), all_unknown_parts

    def _copy_template(self, src_ws, dst_ws):
        """テンプレートシートをコピー"""
        # 列幅をコピー
        for col_idx in range(1, src_ws.max_column + 1):
            col_letter = get_column_letter(col_idx)
            if src_ws.column_dimensions[col_letter].width:
                dst_ws.column_dimensions[col_letter].width = \
                    src_ws.column_dimensions[col_letter].width

        # 行高さとセルをコピー
        for row_idx in range(1, src_ws.max_row + 1):
            if src_ws.row_dimensions[row_idx].height:
                dst_ws.row_dimensions[row_idx].height = \
                    src_ws.row_dimensions[row_idx].height

            for col_idx in range(1, src_ws.max_column + 1):
                src_cell = src_ws.cell(row=row_idx, column=col_idx)
                dst_cell = dst_ws.cell(row=row_idx, column=col_idx)

                dst_cell.value = src_cell.value
                self._copy_cell_style(src_cell, dst_cell)

        # マージセルをコピー
        for merge_range in src_ws.merged_cells.ranges:
            dst_ws.merge_cells(str(merge_range))

    def _fill_metadata(self, ws, spec: FactorySpec, color_code: str, overrides: dict = None):
        """メタデータを埋め込む

        Args:
            ws: ワークシート
            spec: FactorySpec
            color_code: 色コード
            overrides: UIからのオーバーライド値
        """
        mt = self.metadata_template
        ov = overrides or {}

        # SEASON
        if "season_row" in mt:
            season = ov.get("season", "26SS")
            ws.cell(row=mt["season_row"], column=mt["season_col"]).value = season

        # CATEGORY
        if "category_row" in mt:
            category = ov.get("category", "")
            ws.cell(row=mt["category_row"], column=mt["category_col"]).value = category

        # SAMPLE SIZE
        if "sample_size_row" in mt:
            sample_size = ov.get("sample_size")
            if sample_size:
                # 数値に変換可能なら数値で
                try:
                    ws.cell(row=mt["sample_size_row"], column=mt["sample_size_col"]).value = int(float(sample_size))
                except:
                    ws.cell(row=mt["sample_size_row"], column=mt["sample_size_col"]).value = sample_size
            else:
                # デフォルト: specから取得
                size = spec.sample_size.replace("#", "").replace(".", "").strip()
                try:
                    ws.cell(row=mt["sample_size_row"], column=mt["sample_size_col"]).value = int(float(size[:2]))
                except:
                    ws.cell(row=mt["sample_size_row"], column=mt["sample_size_col"]).value = size

        # CUSTOMER
        if "customer_row" in mt:
            customer = ov.get("customer", spec.customer or "MIZUNO")
            ws.cell(row=mt["customer_row"], column=mt["customer_col"]).value = customer

        # NICKNAME
        if "nickname_row" in mt:
            nickname = ov.get("nickname", "")
            ws.cell(row=mt["nickname_row"], column=mt["nickname_col"]).value = nickname

        # SIZE RANGE
        if "size_range_row" in mt:
            size_range = ov.get("size_range", "")
            ws.cell(row=mt["size_range_row"], column=mt["size_range_col"]).value = size_range

        # PLAN NO.
        if "plan_no_row" in mt:
            plan_no_prefix = ov.get("plan_no_prefix", spec.sample_no)
            ws.cell(row=mt["plan_no_row"], column=mt["plan_no_col"]).value = f"{plan_no_prefix}{color_code}"

        # COUNTRY
        if "country_row" in mt:
            country = ov.get("country", "VIETNAM")
            ws.cell(row=mt["country_row"], column=mt["country_col"]).value = country

        # GENDER
        if "gender_row" in mt:
            gender = ov.get("gender", "")
            ws.cell(row=mt["gender_row"], column=mt["gender_col"]).value = gender

        # FACTORY
        if "factory_row" in mt:
            factory = ov.get("factory", "MEC")
            ws.cell(row=mt["factory_row"], column=mt["factory_col"]).value = factory

        # ITEM NO.（空欄または手動入力）
        # 正解例から推測不能のため空欄

        # LAST
        if "last_row" in mt:
            last = ov.get("last", spec.last_no)
            ws.cell(row=mt["last_row"], column=mt["last_col"]).value = last

    def _fill_parts(self, ws, spec: FactorySpec, color_code: str, match_cache: dict) -> list[dict]:
        """
        部品情報を埋め込む（空白行なし、連番）。

        Returns:
            このシートで未確定だった部品のリスト
        """
        unknown_parts = []

        # データ用フォント（Meiryo UI, size=10）
        data_font = Font(name='Meiryo UI', size=10)

        # セクションごとの開始行を取得
        section_start_rows = self._get_section_start_rows(ws)

        # セクションごとにデータがある部品を収集
        section_parts = {"UPPER": [], "BOTTOM": [], "SUNDRIES": []}

        for part in spec.parts:
            match_result = match_cache.get(part.cn_name)
            if not match_result:
                continue

            # match_type が "unknown" の場合のみ未確定部品とする
            # cn_en_mapping にある部品（exact, normalized等）は row_in_template がなくても出力
            if match_result.match_type == "unknown":
                unknown_parts.append({
                    "cn_name": part.cn_name,
                    "material": part.material,
                    "supplier": part.supplier
                })
                continue

            # この色に対応する色情報があるかチェック
            part_color = part.colors.get(color_code)
            if not part_color:
                continue  # この色のデータがない部品はスキップ

            # セクションに追加（parts_master にない場合は UPPER をデフォルトとする）
            section = match_result.section or "UPPER"
            section_parts[section].append({
                "part": part,
                "match_result": match_result,
                "part_color": part_color
            })

        # セクションごとに連番で出力
        for section in ["UPPER", "BOTTOM", "SUNDRIES"]:
            if section not in section_start_rows:
                continue

            start_row = section_start_rows[section] + 1  # セクションヘッダの次の行から
            parts_list = section_parts[section]

            for idx, item in enumerate(parts_list):
                row = start_row + idx
                part = item["part"]
                match_result = item["match_result"]
                part_color = item["part_color"]

                # 部品番号（列1）- 連番
                cell = ws.cell(row=row, column=1, value=idx + 1)
                cell.font = data_font

                # 英語名（列2）
                if match_result.en_name and not match_result.en_name.startswith("UNKNOWN"):
                    cell = ws.cell(row=row, column=2, value=match_result.en_name)
                    cell.font = data_font

                # 色情報
                en_color, color_no = self._translate_color(part_color.color)

                # COLOR 列（7）
                cell = ws.cell(row=row, column=7, value=en_color)
                cell.font = data_font

                # COLOR No. 列（8）- _translate_colorから返された変換済みcolor_noを使用
                formatted_color_no = self._format_color_no(color_no) if color_no != "−" else "−"
                cell = ws.cell(row=row, column=8, value=formatted_color_no)
                cell.font = data_font

                # SUPPLIER 列（9）
                if part.supplier:
                    supplier = self._normalize_supplier(part.supplier)
                    cell = ws.cell(row=row, column=9, value=supplier)
                    cell.font = data_font

                # MATERIAL 列（4）
                material_to_use = None
                if part_color and part_color.material:
                    material_to_use = part_color.material
                elif part.material:
                    material_to_use = part.material

                if material_to_use:
                    material = self._normalize_material(material_to_use)
                    cell = ws.cell(row=row, column=4, value=material)
                    cell.font = data_font

                # UOM 列（10）
                if match_result.uom:
                    cell = ws.cell(row=row, column=10, value=match_result.uom)
                    cell.font = data_font

        return unknown_parts

    def _get_section_start_rows(self, ws) -> dict[str, int]:
        """セクションの開始行を検出"""
        section_rows = {}
        for row_num in range(1, ws.max_row + 1):
            cell_a = ws.cell(row=row_num, column=1).value
            cell_b = ws.cell(row=row_num, column=2).value

            if cell_a == "A" and cell_b == "UPPER":
                section_rows["UPPER"] = row_num
            elif cell_a == "B" and cell_b == "BOTTOM":
                section_rows["BOTTOM"] = row_num
            elif cell_a == "C" and cell_b == "SUNDRIES":
                section_rows["SUNDRIES"] = row_num

        return section_rows

    def _add_unknown_parts_section(self, ws, unknown_parts: list[dict], plan_no: str):
        """
        シート末尾に未確定部品セクションを追加する。

        Args:
            ws: ワークシート
            unknown_parts: 未確定部品リスト
            plan_no: PLAN NO.（シート名）
        """
        # シートの最終行を取得
        start_row = ws.max_row + 3  # 3行空ける

        # ヘッダ行（※ "=" で始めるとExcelが数式と誤認するため "【】" を使用）
        ws.cell(row=start_row, column=1).value = "【未確定部品（要確認）】"
        ws.cell(row=start_row, column=1).font = Font(bold=True, color="FF0000")

        # 列ヘッダ
        header_row = start_row + 1
        ws.cell(row=header_row, column=1).value = "No."
        ws.cell(row=header_row, column=2).value = "PARTS原文"
        ws.cell(row=header_row, column=3).value = "PLAN NO."
        ws.cell(row=header_row, column=4).value = "備考"

        for col in range(1, 5):
            ws.cell(row=header_row, column=col).font = Font(bold=True)

        # 未確定部品を列挙
        for idx, part in enumerate(unknown_parts, 1):
            row = header_row + idx
            ws.cell(row=row, column=1).value = idx
            ws.cell(row=row, column=2).value = part["cn_name"]
            ws.cell(row=row, column=3).value = plan_no
            ws.cell(row=row, column=4).value = "部位名管理ページから追加可能"

    def _format_color_no(self, color_no: str) -> str:
        """色番号をフォーマット（19-4024TPG -> 19-4024 TPG）"""
        if not color_no:
            return "−"
        # TPG/TCX/TPX の前にスペースを挿入
        formatted = re.sub(r"(\d{4})(TPG|TCX|TPX)", r"\1 \2", color_no)
        return formatted

    def _normalize_material(self, material: str) -> str:
        """材料表記を正規化"""
        # 複数行を1行に
        material = material.replace("\n", " ")

        # 寸法の正規化（54"*1.2m/m → 1.2mm）
        material = re.sub(r'\d+"[\*x]', '', material)
        material = re.sub(r'm/m', 'mm', material)

        # 余分な空白を削除
        material = re.sub(r'\s+', ' ', material).strip()

        return material

    def _normalize_supplier(self, supplier: str) -> str:
        """サプライヤー名を正規化（config/supplier_mapping.json を使用）"""
        if not supplier:
            return supplier
        # config/supplier_mapping.json でマッピング
        return self.supplier_mapping.get(supplier, supplier)

    def _fill_mold_numbers(self, ws, spec: FactorySpec):
        """Mold No. を埋め込む"""
        # BOTTOM セクションの部品を検索
        for part_info in self.parts_master:
            if part_info["section"] != "BOTTOM":
                continue

            row = part_info.get("row_in_template")
            en_name = part_info.get("en_name", "")

            if row is None:
                continue

            # Mold No. 列は 3
            mold_no = None

            if en_name in ["MIDSOLE", "WAVE EVA"]:
                # EVA Mold No.
                mold_no = spec.eva_mold_no
            elif en_name == "OUTSOLE":
                # RB Mold No.
                mold_no = spec.rb_mold_no

            if mold_no:
                # "MF-128MEC" -> "MF128MEC" のように正規化
                mold_no = mold_no.replace("-", "")
                ws.cell(row=row, column=3).value = mold_no


def main():
    """メイン処理"""
    import sys

    base_dir = Path(__file__).parent.parent

    # パス設定
    factory_spec_path = base_dir / "data" / "factory_spec.xlsx"
    template_path = base_dir / "data" / "sample_format.xlsx"
    output_dir = base_dir / "outputs"
    config_dir = base_dir / "config"

    # コマンドライン引数
    if len(sys.argv) > 1:
        factory_spec_path = Path(sys.argv[1])

    # まず Parts Master を抽出
    from extract_mizuno_master import extract_parts_master, save_parts_master

    mizuno_file = base_dir / "data" / "muzuno_format修正.xlsx"
    if mizuno_file.exists():
        print("Extracting Parts Master...")
        master = extract_parts_master(mizuno_file, config_dir=config_dir)
        save_parts_master(master, output_dir)

    # factory_spec 解析
    print(f"\nParsing factory spec: {factory_spec_path}")
    spec = parse_factory_spec(factory_spec_path)

    # ワークブック生成
    print("\nGenerating workbook...")
    config = GenerationConfig(
        use_llm=False,  # デフォルトOFF
        fuzzy_threshold=80.0
    )

    generator = WorkbookGenerator(
        template_path=template_path,
        output_dir=output_dir,
        config_dir=config_dir,
        config=config
    )

    output_path, unknown_parts = generator.generate(spec)

    # 未知部品レポート
    if unknown_parts:
        from build_dictionary import generate_unknown_report
        report_path = output_dir / "unknown_parts_report.json"
        generate_unknown_report(
            {p["cn_name"]: type("R", (), {"en_name": p["best_match"]["en_name"],
                                          "confidence": p["best_match"]["confidence"],
                                          "match_type": "unknown"})()
             for p in unknown_parts},
            str(factory_spec_path),
            report_path
        )
        print(f"\nUnknown parts report: {report_path}")

    print(f"\nOutput: {output_path}")


if __name__ == "__main__":
    main()
