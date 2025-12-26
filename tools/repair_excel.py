"""
repair_excel.py
===============
破損したExcelファイルを修復するユーティリティ

対応する問題:
1. .xlsxファイルのZIP圧縮形式の問題
2. 拡張子が間違っている（.xlsxだが中身は.xls）
3. .xlsファイルの.xlsx変換
"""

import sys
import zipfile
import tempfile
import os
from pathlib import Path


def check_file_type(filepath: Path) -> str:
    """ファイルの実際の形式を判定する"""
    with open(filepath, 'rb') as f:
        header = f.read(8)

    if header[:4] == b'PK\x03\x04':
        return 'xlsx'  # ZIP形式 = xlsx
    elif header[:8] == b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1':
        return 'xls'   # OLE形式 = xls
    else:
        return 'unknown'


def repair_xlsx(filepath: Path, output_path: Path = None) -> Path:
    """
    .xlsxファイルを修復（再圧縮）する

    Args:
        filepath: 元のファイルパス
        output_path: 出力パス（省略時は _repaired.xlsx を付与）

    Returns:
        修復後のファイルパス
    """
    if output_path is None:
        output_path = filepath.parent / f"{filepath.stem}_repaired.xlsx"

    with tempfile.TemporaryDirectory() as tmpdir:
        tmppath = Path(tmpdir)

        # 解凍
        with zipfile.ZipFile(filepath, 'r') as zf:
            zf.extractall(tmppath)

        # 再圧縮
        with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            for root, _, files in os.walk(tmppath):
                for file in files:
                    file_path = Path(root) / file
                    arcname = file_path.relative_to(tmppath)
                    zf.write(file_path, arcname)

    return output_path


def convert_xls_to_xlsx(filepath: Path, output_path: Path = None) -> Path:
    """
    .xlsファイルを.xlsxに変換する

    Args:
        filepath: 元のファイルパス
        output_path: 出力パス（省略時は .xlsx 拡張子で保存）

    Returns:
        変換後のファイルパス
    """
    try:
        import xlrd
        from openpyxl import Workbook
    except ImportError:
        print("xlrd と openpyxl が必要です")
        print("pip install xlrd openpyxl")
        sys.exit(1)

    if output_path is None:
        output_path = filepath.parent / f"{filepath.stem}.xlsx"

    # xlrdで読み込み
    xls_book = xlrd.open_workbook(filepath)

    # openpyxlで新規作成
    xlsx_book = Workbook()
    xlsx_book.remove(xlsx_book.active)  # デフォルトシートを削除

    for sheet_name in xls_book.sheet_names():
        xls_sheet = xls_book.sheet_by_name(sheet_name)
        xlsx_sheet = xlsx_book.create_sheet(title=sheet_name)

        for row_idx in range(xls_sheet.nrows):
            for col_idx in range(xls_sheet.ncols):
                cell_value = xls_sheet.cell_value(row_idx, col_idx)
                xlsx_sheet.cell(row=row_idx + 1, column=col_idx + 1, value=cell_value)

    xlsx_book.save(output_path)
    return output_path


def repair_excel(filepath: Path) -> Path:
    """
    Excelファイルを自動判定して修復/変換する

    Args:
        filepath: 修復対象のファイル

    Returns:
        修復後のファイルパス
    """
    filepath = Path(filepath)
    if not filepath.exists():
        raise FileNotFoundError(f"ファイルが見つかりません: {filepath}")

    actual_type = check_file_type(filepath)
    extension = filepath.suffix.lower()

    print(f"ファイル: {filepath.name}")
    print(f"拡張子: {extension}")
    print(f"実際の形式: {actual_type}")
    print()

    # 拡張子と実際の形式が不一致
    if extension in ['.xlsx', '.xlsm'] and actual_type == 'xls':
        print("→ 拡張子は.xlsxですが、中身は.xls形式です")
        print("→ .xlsxに変換します...")
        output = convert_xls_to_xlsx(filepath)
        print(f"変換完了: {output}")
        return output

    # xlsxだが読み込めない場合
    if actual_type == 'xlsx':
        from openpyxl import load_workbook
        try:
            load_workbook(filepath)
            print("→ ファイルは正常です")
            return filepath
        except Exception as e:
            print(f"→ 読み込みエラー: {e}")
            print("→ 再圧縮で修復を試みます...")
            output = repair_xlsx(filepath)
            load_workbook(output)  # 確認
            print(f"修復完了: {output}")
            return output

    # .xls形式
    if actual_type == 'xls':
        print("→ .xls形式を.xlsxに変換します...")
        output = convert_xls_to_xlsx(filepath)
        print(f"変換完了: {output}")
        return output

    raise ValueError(f"未対応のファイル形式です: {actual_type}")


def main():
    """コマンドライン実行用"""
    if len(sys.argv) < 2:
        print("使い方: python repair_excel.py <ファイルパス> [<ファイルパス2> ...]")
        print()
        print("例:")
        print("  python repair_excel.py broken.xlsx")
        print("  python repair_excel.py *.xlsx")
        sys.exit(1)

    for filepath in sys.argv[1:]:
        print("=" * 50)
        try:
            result = repair_excel(filepath)
            print(f"✓ 成功: {result}")
        except Exception as e:
            print(f"✗ 失敗: {e}")
        print()


if __name__ == "__main__":
    main()
