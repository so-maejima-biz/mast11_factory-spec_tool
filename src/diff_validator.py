"""
diff_validator.py
=================
生成された mizuno_generated.xlsx と正解例 mizuno_format修正.xlsx を
セル単位で比較し、差分レポートを出力する。

機能:
- シート単位の比較
- セル値の差分検出
- 一致率計算
- 差分レポート生成（JSON/コンソール）
"""

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import openpyxl
from openpyxl.utils import get_column_letter


@dataclass
class CellDifference:
    """セル差分"""
    cell: str  # "A1" 形式
    row: int
    column: int
    expected: Any
    actual: Any
    diff_type: str  # "value_mismatch", "missing", "extra"


@dataclass
class SheetComparison:
    """シート比較結果"""
    sheet_name: str
    total_cells: int
    matched_cells: int
    differences: list[CellDifference] = field(default_factory=list)

    @property
    def match_rate(self) -> float:
        if self.total_cells == 0:
            return 1.0
        return self.matched_cells / self.total_cells


@dataclass
class ComparisonReport:
    """比較レポート"""
    generated_at: str
    expected_file: str
    actual_file: str
    sheets: list[SheetComparison] = field(default_factory=list)

    @property
    def overall_match_rate(self) -> float:
        if not self.sheets:
            return 1.0
        total = sum(s.total_cells for s in self.sheets)
        matched = sum(s.matched_cells for s in self.sheets)
        return matched / total if total > 0 else 1.0


class DiffValidator:
    """Excel差分検証器"""

    # 比較対象外の列（変動が想定される列）
    SKIP_COLUMNS = {
        6: "ITEM NO.",  # 自動生成不可
    }

    # 比較対象外の行
    SKIP_ROWS = set()

    # 値の正規化設定
    NORMALIZE_VALUES = True

    def __init__(
        self,
        expected_path: str | Path,
        actual_path: str | Path,
        ignore_columns: list[int] = None,
        ignore_rows: list[int] = None
    ):
        self.expected_path = Path(expected_path)
        self.actual_path = Path(actual_path)

        self.ignore_columns = set(ignore_columns or [])
        self.ignore_columns.update(self.SKIP_COLUMNS.keys())

        self.ignore_rows = set(ignore_rows or [])
        self.ignore_rows.update(self.SKIP_ROWS)

    def _normalize_value(self, value: Any) -> str:
        """値を正規化して比較可能にする"""
        if value is None:
            return ""

        s = str(value).strip()

        # 空白の正規化
        s = " ".join(s.split())

        # 数値の正規化
        try:
            f = float(s)
            if f == int(f):
                return str(int(f))
            return str(f)
        except (ValueError, TypeError):
            pass

        return s

    def _compare_sheets(
        self,
        expected_ws,
        actual_ws,
        sheet_name: str
    ) -> SheetComparison:
        """2つのシートを比較する"""
        differences = []
        total_cells = 0
        matched_cells = 0

        max_row = max(expected_ws.max_row, actual_ws.max_row)
        max_col = max(expected_ws.max_column, actual_ws.max_column)

        for row in range(1, max_row + 1):
            if row in self.ignore_rows:
                continue

            for col in range(1, max_col + 1):
                if col in self.ignore_columns:
                    continue

                total_cells += 1

                expected_val = expected_ws.cell(row=row, column=col).value
                actual_val = actual_ws.cell(row=row, column=col).value

                expected_norm = self._normalize_value(expected_val)
                actual_norm = self._normalize_value(actual_val)

                if expected_norm == actual_norm:
                    matched_cells += 1
                else:
                    cell_ref = f"{get_column_letter(col)}{row}"

                    diff_type = "value_mismatch"
                    if expected_norm and not actual_norm:
                        diff_type = "missing"
                    elif not expected_norm and actual_norm:
                        diff_type = "extra"

                    differences.append(CellDifference(
                        cell=cell_ref,
                        row=row,
                        column=col,
                        expected=expected_val,
                        actual=actual_val,
                        diff_type=diff_type
                    ))

        return SheetComparison(
            sheet_name=sheet_name,
            total_cells=total_cells,
            matched_cells=matched_cells,
            differences=differences
        )

    def validate(self) -> ComparisonReport:
        """
        2つのExcelファイルを比較する。

        Returns:
            ComparisonReport
        """
        expected_wb = openpyxl.load_workbook(self.expected_path, data_only=True)
        actual_wb = openpyxl.load_workbook(self.actual_path, data_only=True)

        report = ComparisonReport(
            generated_at=datetime.now().isoformat(),
            expected_file=str(self.expected_path),
            actual_file=str(self.actual_path)
        )

        # 共通シートを比較
        expected_sheets = set(expected_wb.sheetnames)
        actual_sheets = set(actual_wb.sheetnames)
        common_sheets = expected_sheets & actual_sheets

        for sheet_name in sorted(common_sheets):
            expected_ws = expected_wb[sheet_name]
            actual_ws = actual_wb[sheet_name]

            comparison = self._compare_sheets(expected_ws, actual_ws, sheet_name)
            report.sheets.append(comparison)

        # 欠損シート
        missing_sheets = expected_sheets - actual_sheets
        for sheet_name in missing_sheets:
            report.sheets.append(SheetComparison(
                sheet_name=sheet_name,
                total_cells=0,
                matched_cells=0,
                differences=[CellDifference(
                    cell="SHEET",
                    row=0,
                    column=0,
                    expected=sheet_name,
                    actual=None,
                    diff_type="missing"
                )]
            ))

        expected_wb.close()
        actual_wb.close()

        return report

    def save_report(
        self,
        report: ComparisonReport,
        output_path: str | Path,
        format: str = "json"
    ):
        """
        レポートを保存する。

        Args:
            report: ComparisonReport
            output_path: 出力パス
            format: "json" または "text"
        """
        output_path = Path(output_path)

        if format == "json":
            data = {
                "generated_at": report.generated_at,
                "expected_file": report.expected_file,
                "actual_file": report.actual_file,
                "overall_match_rate": report.overall_match_rate,
                "sheets": []
            }

            for sheet in report.sheets:
                sheet_data = {
                    "sheet_name": sheet.sheet_name,
                    "total_cells": sheet.total_cells,
                    "matched_cells": sheet.matched_cells,
                    "match_rate": sheet.match_rate,
                    "difference_count": len(sheet.differences),
                    "differences": [
                        {
                            "cell": d.cell,
                            "expected": str(d.expected) if d.expected else None,
                            "actual": str(d.actual) if d.actual else None,
                            "type": d.diff_type
                        }
                        for d in sheet.differences[:100]  # 最大100件
                    ]
                }
                data["sheets"].append(sheet_data)

            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

        else:
            lines = [
                f"=== Diff Validation Report ===",
                f"Generated: {report.generated_at}",
                f"Expected: {report.expected_file}",
                f"Actual: {report.actual_file}",
                f"Overall Match Rate: {report.overall_match_rate:.2%}",
                "",
            ]

            for sheet in report.sheets:
                lines.append(f"--- {sheet.sheet_name} ---")
                lines.append(f"Match Rate: {sheet.match_rate:.2%} "
                           f"({sheet.matched_cells}/{sheet.total_cells})")
                lines.append(f"Differences: {len(sheet.differences)}")

                for d in sheet.differences[:20]:
                    lines.append(f"  {d.cell}: '{d.expected}' -> '{d.actual}' ({d.diff_type})")

                if len(sheet.differences) > 20:
                    lines.append(f"  ... and {len(sheet.differences) - 20} more")
                lines.append("")

            with open(output_path, "w", encoding="utf-8") as f:
                f.write("\n".join(lines))

    def print_summary(self, report: ComparisonReport):
        """レポートのサマリを表示"""
        print(f"\n=== Diff Validation Summary ===")
        print(f"Overall Match Rate: {report.overall_match_rate:.2%}")
        print()

        for sheet in report.sheets:
            status = "OK" if sheet.match_rate >= 0.95 else "DIFF"
            print(f"[{status}] {sheet.sheet_name}: "
                  f"{sheet.match_rate:.2%} "
                  f"({len(sheet.differences)} diffs)")

            # 主要な差分を表示
            if sheet.differences and sheet.match_rate < 0.95:
                for d in sheet.differences[:5]:
                    print(f"      {d.cell}: '{d.expected}' != '{d.actual}'")


def validate_files(
    expected_path: str | Path,
    actual_path: str | Path,
    output_dir: str | Path = None
) -> ComparisonReport:
    """
    便利関数: 2つのファイルを比較してレポートを生成する。
    """
    validator = DiffValidator(expected_path, actual_path)
    report = validator.validate()

    if output_dir:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        validator.save_report(
            report,
            output_dir / "diff_report.json",
            format="json"
        )
        validator.save_report(
            report,
            output_dir / "diff_report.txt",
            format="text"
        )

    validator.print_summary(report)

    return report


def main():
    """メイン処理"""
    import sys

    base_dir = Path(__file__).parent.parent

    # デフォルトパス
    expected_path = base_dir / "data" / "muzuno_format修正.xlsx"
    actual_path = base_dir / "outputs" / "mizuno_generated.xlsx"
    output_dir = base_dir / "outputs"

    # コマンドライン引数
    if len(sys.argv) > 1:
        actual_path = Path(sys.argv[1])
    if len(sys.argv) > 2:
        expected_path = Path(sys.argv[2])

    if not expected_path.exists():
        print(f"ERROR: Expected file not found: {expected_path}")
        sys.exit(1)

    if not actual_path.exists():
        print(f"ERROR: Actual file not found: {actual_path}")
        sys.exit(1)

    print(f"Comparing:")
    print(f"  Expected: {expected_path}")
    print(f"  Actual: {actual_path}")

    report = validate_files(expected_path, actual_path, output_dir)

    # 終了コード
    if report.overall_match_rate < 0.9:
        sys.exit(1)


if __name__ == "__main__":
    main()
