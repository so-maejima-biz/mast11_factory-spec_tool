# CLAUDE.md - Factory Spec Converter

## プロジェクト概要
中国工場の仕様書（Excel）をミズノフォーマットに変換するツール

## 主要ファイル
- `app/ui_streamlit.py` - Streamlit UI
- `src/generate_workbook.py` - Excel生成ロジック
- `src/parse_factory_spec.py` - 工場仕様書パーサー
- `config/` - 設定ファイル群

## 基本原則
- **ルール推測実行の禁止**: ユーザーが明示的に指示していない変更を勝手に行わない
- **設定ファイル保護**: 部分更新時に指示されていない部分を削除しない
- **既存パターン遵守**: 新しいコードは既存のスタイル・パターンに合わせる

## コード編集の前に
- 目的とスコープを明確にしてからファイルに触れる
- **方針 → タスク一覧 → 確認** の順で提示し、許可を得てから実装
- 編集後は、何を変更したか要約する

> 詳細なワークフローは `.claude/skills/format-addition/` を参照

## Pythonプロジェクト (.venv)
作業開始前に仮想環境を確認:
```bash
which python              # venv のパスが表示されるはず
python -c "import sys; print(sys.prefix)"
```

## よく使うコマンド
```bash
# 開発サーバー起動
streamlit run app/ui_streamlit.py

# 依存関係インストール
pip install -r requirements.txt
```

## コーディング規約
- コメント: 日本語・英語併記可
- 関数名・変数名: snake_case
- クラス名: PascalCase
- 型ヒント推奨

## 避けるパターン
- ハードコードされたファイルパス・マジックナンバー
- try-except での例外握りつぶし（最低限ログ出力）
- 既存コードのスタイルを無視した実装

## プロジェクトスキル
詳細な手順は `.claude/skills/` にあります:
- `format-addition/` - 新規顧客フォーマット追加ワークフロー

## ドキュメント
プロジェクト詳細は `docs/` を参照:
- `specification.md` - 技術仕様書
- `conversion_rules_mizuno.md` - 変換ルール

## 個人用メモ
端末固有の設定は `CLAUDE.local.md` に記載（git管理外）。
