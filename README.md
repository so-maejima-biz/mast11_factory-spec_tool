# Factory Spec to Mizuno Format Converter

中国語工場仕様書（factory_spec.xlsx）からミズノ向け標準フォーマット（mizuno_format）への自動変換ツール。

---

## ユーザー向けマニュアル

**一般ユーザーの方（操作方法を知りたい方）は [docs/user_manual_mac.md](docs/user_manual_mac.md) を参照してください。**

以下は開発者・技術者向けの情報です。

---

## 機能

- factory_spec.xlsx の自動解析（ラベルベース、座標ベタ書き禁止）
- 部品名の中国語→英語自動変換（辞書＋Fuzzyマッチ）
- 色別シート自動生成
- Mold No. 自動埋め込み
- 未知部品レポート生成
- Streamlit UI

## クイックスタート

### 起動方法

`start.command` をダブルクリックするだけで起動できます。
（初回は自動で環境構築が行われます）

詳細な操作手順は [docs/user_manual_mac.md](docs/user_manual_mac.md) を参照してください。

### コマンドライン実行（開発者向け）

```bash
# 仮想環境有効化
source venv/bin/activate

# UI起動
streamlit run app/ui_streamlit.py

# または直接実行
python src/generate_workbook.py
```

## 出力ファイル

```
outputs/
├── mizuno_generated.xlsx       # 生成結果
└── unknown_parts_report.json   # 未知部品レポート
```

※ 設定ファイル（cn_en_mapping.json, parts_master.json 等）は `config/` で管理

## オプション機能

### LLM補完（Ollama）

未知の部品名をローカルLLMで推測する機能（デフォルトOFF）。

#### Ollamaのインストール

1. https://ollama.com からダウンロード・インストール
2. ターミナルでモデルをダウンロード:
   ```bash
   ollama pull qwen2.5:7b
   ```
3. Ollamaを起動（インストール後は自動起動）
4. UIのサイドバー「詳細設定」→「LLM補完を使用」をON

**注意**: LLMがなくても変換は正常に動作します。オプション機能です。

## コード構成（開発者向け）

```
project/
├── app/
│   └── ui_streamlit.py         # Streamlit UI
├── src/
│   ├── config_loader.py        # 設定ファイル読み込み（一元管理）
│   ├── parse_factory_spec.py   # factory_spec.xlsx 解析
│   ├── build_dictionary.py     # 部品名マッチング（Fuzzy/LLM）
│   └── generate_workbook.py    # Excel生成
├── config/                     # 設定ファイル ★編集可能
│   ├── cn_en_mapping.json      # 中国語→英語 部品名マッピング
│   ├── parts_master.json       # 部品マスタ（セクション、UOM等）
│   ├── color_mapping.json      # 色変換辞書
│   ├── tpg_codes.json          # TPGコード→色名辞書
│   └── supplier_mapping.json   # サプライヤー名変換辞書
├── data/
│   ├── factory_spec.xlsx       # 入力ファイル
│   └── sample_format.xlsx      # テンプレート
└── outputs/                    # 生成結果
```

### 処理フロー

1. `parse_factory_spec.py` - factory_spec.xlsx をラベルベースで解析
2. `build_dictionary.py` - 中国語部品名を英語にマッチング（辞書 → Fuzzy → LLM）
3. `generate_workbook.py` - テンプレートに値を埋め込み、色別シートを生成

## ドキュメント

| ドキュメント | 内容 |
|--------------|------|
| [docs/user_manual_mac.md](docs/user_manual_mac.md) | ユーザー向け操作マニュアル |
| [docs/specification.md](docs/specification.md) | 技術仕様・設計詳細 |
