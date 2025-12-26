# Factory Spec Converter 技術仕様書

## 1. システム概要

### 1.1 目的
中国語の工場仕様書（factory_spec.xlsx）から、顧客向けの標準フォーマットへ自動変換するツール。

### 1.2 対応フォーマット

| 顧客 | ステータス | 入力形式 | 出力形式 |
|------|-----------|---------|---------|
| **Mizuno** | 実装済み | factory_spec.xlsx (Sheet2) | テンプレートベース |
| **Mikihouse** | 実装済み | INPUTファイル (Row 1ヘッダー) | 新規生成 |

### 1.3 アーキテクチャ概念

```
┌─────────────────────────────────────────────────────────────────┐
│                        Factory Spec Converter                    │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────────┐     ┌──────────────────────────────────┐  │
│  │   入力層         │     │   出力層（顧客別）                │  │
│  │                  │     │                                  │  │
│  │ ┌──────────────┐ │     │  ┌────────────┐ ┌────────────┐  │  │
│  │ │Mizuno Input  │─┼────▶│  │  Mizuno    │ │ Mikihouse  │  │  │
│  │ │(Sheet2形式)  │ │     │  │ Generator  │ │ Generator  │  │  │
│  │ └──────────────┘ │     │  └────────────┘ └────────────┘  │  │
│  │ ┌──────────────┐ │     │                                  │  │
│  │ │Mikihouse     │─┼────▶│  (将来: 顧客追加可能)            │  │
│  │ │Input (Row1)  │ │     │                                  │  │
│  │ └──────────────┘ │     └──────────────────────────────────┘  │
│  └──────────────────┘                                            │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │   共通コンポーネント                                      │   │
│  │   - 設定ファイル管理 (config_loader.py)                  │   │
│  │   - 部品名マッチング (build_dictionary.py)               │   │
│  │   - メタデータ編集UI（Mizuno）                            │   │
│  │   - 部品名翻訳 + フォーマット変換（Mikihouse）            │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

### 1.4 設計原則

| 原則 | 説明 |
|------|------|
| **入力の共通化** | factory_spec.xlsx のパースロジックは顧客間で共通 |
| **出力の分離** | 顧客ごとに異なるテンプレート・設定ファイルを使用 |
| **設定駆動** | コード変更なしで新しい顧客対応を追加可能（目標） |
| **後方互換性** | 新顧客追加時に既存顧客の機能を壊さない |

---

## 2. 入力仕様（共通）

### 2.1 factory_spec.xlsx

全顧客で共通の入力ファイル。

- **シート**: Sheet2（メインデータ）
- **構造**: 非正規化されたExcelレイアウト

#### ヘッダ情報（ラベルベース検出）

| ラベル | 取得対象 | 用途 |
|--------|----------|------|
| "樣品編號" | 右隣セルから取得 | シート名プレフィックス、PLAN NO. |
| "樣品顏色" | 右隣セル群から取得 | 色コード（A001, A002...） |
| "樣品SIZE" | 右隣セルから取得 | SAMPLE SIZE, SIZE RANGE |
| "客戶" | 右隣セルから取得 | CUSTOMER |
| "楦頭編號" | 右隣セルから取得 | LAST No. |
| "EVA模編號" | 右隣セルから取得 | Mold No. (MIDSOLE, WAVE EVA) |
| "RB模編號" | 右隣セルから取得 | Mold No. (OUTSOLE) |
| "鞋墊模編號" | 右隣セルから取得 | Mold No. (INSOLE) |

#### 部品表

| 列 | 内容 |
|-----|------|
| NO | 部品番号 |
| 中文名称 | 部品名（中国語） |
| 材料 | 材料情報 |
| A001, A002... | 色別情報（色名 + TPGコード） |
| 廠商 | サプライヤー名 |

### 2.2 解析後のデータ構造（FactorySpec）

```python
@dataclass
class FactorySpec:
    sample_no: str          # 樣品編號（例: "F605"）
    colors: list[str]       # 色コード（例: ["A001", "A002", ...]）
    sample_size: str        # 樣品SIZE（例: "#27.0（22.0-28.0）"）
    last_no: str            # 楦頭編號（例: "8N-061UNW"）
    customer: str           # 客戶（例: "MIZUNO"）
    eva_mold_no: str        # EVA模編號
    rb_mold_no: str         # RB模編號
    insole_mold_no: str     # 鞋墊模編號
    parts: list[PartInfo]   # 部品リスト
```

### 2.3 メタデータ解析ルール

#### SAMPLE SIZE と SIZE RANGE の分離

入力形式（全角・半角括弧両対応）:
- `#27.0（22.0-28.0）` または `#27.0(22.0-28.0)`

出力:
- SAMPLE SIZE: `27.0`（# 除去、小数点第一位まで）
- SIZE RANGE: `22.0-28.0`（括弧内を抽出）

---

## 3. 出力仕様（顧客別）

### 3.1 対応顧客一覧

| 顧客 | テンプレート | ステータス | 生成方式 |
|------|-------------|-----------|---------|
| Mizuno | `data/sample_format.xlsx` | 実装済み | テンプレートベース |
| Mikihouse | なし（新規生成） | 実装済み | スクラッチ生成 |

### 3.2 設定ファイル構成

```
config/
├── parts_master.json       # 共通部品マスタ（cn_names→en_name変換）
├── color_mapping.json      # 共通色マッピング（中国語→英語）
├── tpg_codes.json          # 共通TPGコード辞書
└── supplier_mapping.json   # 共通サプライヤーマッピング
```

※ `parts_master.json` 内に Mizuno 用の `section_anchors` と `row_in_template` を統合

---

## 4. Mizuno フォーマット仕様

### 4.1 テンプレート構造

| 領域 | 行範囲 | 内容 |
|------|--------|------|
| ヘッダ | Row 3-7 | メタデータ（SEASON, CUSTOMER, PLAN NO. 等） |
| A: UPPER | Row 11-43 | 上部材料 |
| B: BOTTOM | Row 48-54 | 底部材料（Mold No. あり） |
| C: SUNDRIES | Row 60-61 | その他 |

### 4.2 メタデータ位置

| 項目 | 位置 | ソース | UI編集 |
|------|------|--------|--------|
| SEASON | C3 | デフォルト/UI入力 | ○ |
| CATEGORY | F3 | UI入力 | ○ |
| SAMPLE SIZE | J3 | 樣品SIZE（括弧外） | ○ |
| CUSTOMER | C4 | 客戶 | ○ |
| NICKNAME | F4 | UI入力 | ○ |
| SIZE RANGE | J4 | 樣品SIZE（括弧内） | ○ |
| PLAN NO. | F5 | 樣品編號 + 色コード | ○（プレフィックス） |
| COUNTRY | C6 | デフォルト/UI入力 | ○ |
| GENDER | F6 | UI選択 | ○ |
| FACTORY | C7 | デフォルト/UI入力 | ○ |
| ITEM NO. | F7 | 手動入力 | × |
| LAST | J7 | 楦頭編號 | ○ |

### 4.3 部品列マッピング

| 出力列 | 内容 | ソース |
|--------|------|--------|
| A | No. | parts_master の順序 |
| B | PARTS | parts_master の en_name |
| D | MATERIAL | factory_spec の材料列 |
| G | COLOR | 色変換辞書適用後 |
| H | COLOR No. | TPGコード（フォーマット済み） |
| I | SUPPLIER | サプライヤー変換辞書適用後 |
| J | UOM | parts_master の uom |

詳細なルールは [conversion_rules_mizuno.md](conversion_rules_mizuno.md) を参照。

---

## 5. Mikihouse フォーマット仕様

### 5.1 入力ファイル形式

Mikihouseは独自のINPUTファイル形式を使用。

#### ヘッダー行（Row 1）
| 列 | 内容 | 検出方法 |
|----|------|---------|
| NO | 部品番号 | "NO" 完全一致 |
| 中文名称 | 部品名（中国語） | "中文" を含む |
| 材料 | 材料情報 | "材" を含む |
| 色列（複数） | 色別情報 | 数字で始まるヘッダー |

#### 継続行の処理
- NOがない行でも材料が存在する場合は「継続行」として処理
- 継続行は直前の行の中文名称を継承

### 5.2 出力形式

新規ワークブックをスクラッチで生成（テンプレート不使用）。

| 位置 | 内容 |
|------|------|
| A1 | "MAST11 Co.,Ltd." |
| F1 | 識別子（ユーザー入力） |
| A2 | "SPEC OF PARTS" |
| B3 | "PARTS" |
| D3 | "MATERIAL" |
| E3, F3 | 色ヘッダー（最大2色） |
| Row 4〜 | データ行 |

### 5.3 変換ルール

#### 部品名変換
- `parts_master.json` の `cn_names` → `en_name` を使用
- Fuzzy マッチング（閾値: 60%）

#### 材料フォーマット
| 変換前 | 変換後 | 説明 |
|--------|--------|------|
| `（不可含二甲酸）` | （除去） | 注釈除去 |
| `（参图小兔）` | `　小兔` | 参图パターン変換 |
| `4mm` | `4.0mm` | 小数点追加 |
| `m/m` | `mm` | 単位正規化 |
| `4.0mmK329` | `4.0mm K329` | スペース挿入 |

#### 色値フォーマット
| 変換前 | 変換後 | 説明 |
|--------|--------|------|
| `（参图小兔）` | `小兔` | 参图パターン変換 |
| `420C` | `420 C` | スペース挿入 |
| `11-0105TPG` | `11-0105 TPG` | スペース挿入 |
| `白` | `WHITE` | 色名翻訳 |

#### 色ヘッダー変換
- 末尾の数字を3桁にパディング
- 色名を英語に変換
- 例: `灰绿15` → `BLUE  015`

### 5.4 スタイル設定

| 要素 | フォント | サイズ |
|------|---------|--------|
| ヘッダー (A1, F1) | ＭＳ Ｐゴシック | 16 |
| サブヘッダー (A2) | ＭＳ Ｐゴシック | 11 |
| データ行 | ＭＳ Ｐゴシック | 10 |

---

## 6. 共通コンポーネント

### 6.1 設定ファイル管理（config_loader.py）

#### 機能
- JSON設定ファイルの読み込み・保存
- キャッシュ機構によるパフォーマンス最適化
- `_comment` キーの自動除去（JSONコメント機能）

#### API

```python
class ConfigLoader:
    def load_parts_master() -> list[dict]      # 部品マスタ
    def load_cn_en_mapping() -> dict[str, str] # CN→EN部品名マッピング
    def load_color_mapping() -> dict[str, dict] # 色変換辞書
    def load_tpg_codes() -> dict[str, str]     # TPGコード辞書
    def load_supplier_mapping() -> dict[str, str] # サプライヤー辞書

    def save_parts_master(parts: list[dict])
    def save_color_mapping(mapping: dict)
    def save_tpg_codes(codes: dict)
```

### 6.2 部品名マッチング（build_dictionary.py）

#### マッチング優先順位

1. **完全一致**: parts_master の cn_names と完全一致
2. **正規化一致**: 空白・記号除去後に一致
3. **Fuzzy マッチ**: rapidfuzz による類似度判定（閾値: 80%）
4. **LLM補完**（任意）: Ollama 経由でローカルLLMに問い合わせ

#### 未知部品の処理

- confidence が閾値未満 → unknown_parts_report.json に記録
- シート末尾に「未確定部品」セクションとして出力
- 変換は継続（`UNKNOWN: {cn_name}` として出力）

### 6.3 メタデータ編集UI（Mizuno）

#### ワークフロー

```
1. ファイル選択
   └─▶ file_uploader でアップロード
   └─▶ ファイル変更検出（自動キャッシュクリア）

2. ファイル読み込み
   └─▶ parse_factory_spec() で解析
   └─▶ メタデータ自動抽出（SAMPLE SIZE, SIZE RANGE, LAST 等）

3. メタデータ編集
   └─▶ 基本情報: SEASON, CUSTOMER, PLAN NO.
   └─▶ 製品情報: CATEGORY, NICKNAME, GENDER
   └─▶ サイズ・仕様: SAMPLE SIZE, SIZE RANGE, LAST
   └─▶ 生産情報: COUNTRY, FACTORY（折りたたみ）

4. 変換実行
   └─▶ metadata_overrides として WorkbookGenerator に渡す
```

---

## 7. UI構成

### 7.1 メインアプリケーション

`app/Factory_Spec_Converter.py`

**タブベースUI**（v1.1〜）
- **Mizuno タブ**: Mizuno フォーマット変換
- **Mikihouse タブ**: Mikihouse フォーマット変換

各タブ共通の構成：
1. ファイル選択・アップロード
2. 設定入力（Mizuno: メタデータ編集 / Mikihouse: 識別子入力）
3. 変換実行（出力ファイル名指定）
4. 結果ダウンロード・未知部品表示

**サイドバー**（詳細設定）
- パス設定（通常変更不要）
- 変換オプション（Fuzzy Match閾値等）

### 7.2 管理ページ

| ページ | ファイル | 機能 |
|--------|----------|------|
| 部位名管理 | `app/pages/01_部位名管理.py` | parts_master.json のCRUD |
| 配色名管理 | `app/pages/02_配色名管理.py` | color_mapping.json, tpg_codes.json のCRUD |

---

## 8. エラーハンドリング

### 8.1 エラー分類

| カテゴリ | 例 | 対応 |
|----------|-----|------|
| FATAL | ファイル読み込み失敗 | 処理中断、日本語エラー表示 |
| ERROR | 必須フィールド欠損 | 処理継続、レポート出力 |
| WARNING | 部品マッチング失敗 | 処理継続、unknown_parts記録 |

### 8.2 日本語エラーメッセージ

`get_japanese_error_message()` で例外を日本語に変換。
技術的詳細は折りたたみで表示。

---

## 9. ファイル構成

```
project/
├── app/
│   ├── Factory_Spec_Converter.py  # メインUI（タブベース）
│   └── pages/
│       ├── 01_部位名管理.py       # 部品マスタ管理
│       └── 02_配色名管理.py       # 色・TPGコード管理
├── src/
│   ├── config_loader.py           # 設定ファイル管理（共通）
│   ├── parse_factory_spec.py      # 入力解析（Mizuno用）
│   ├── build_dictionary.py        # 部品マッチング（共通）
│   ├── generate_workbook.py       # 出力生成（Mizuno用）
│   └── generate_workbook_mikihouse.py  # 出力生成（Mikihouse用）
├── config/
│   ├── parts_master.json          # 部品マスタ（共通）
│   ├── color_mapping.json         # 色変換辞書（共通）
│   ├── tpg_codes.json             # TPGコード辞書（共通）
│   └── supplier_mapping.json      # サプライヤー辞書（共通）
├── data/
│   ├── factory_spec.xlsx          # 入力（Mizunoデフォルト）
│   └── sample_format.xlsx         # Mizunoテンプレート
├── outputs/
│   ├── mizuno_generated.xlsx      # Mizuno生成結果
│   ├── mikihouse_generated.xlsx   # Mikihouse生成結果
│   └── unknown_parts_report.json  # 未知部品レポート
└── docs/
    ├── specification.md           # 本仕様書
    ├── conversion_rules_mizuno.md # Mizuno変換ルール
    └── user_manual_mac.md         # 操作マニュアル
```

---

## 10. 拡張性（新顧客対応）

### 10.1 新顧客追加時の作業

1. **テンプレート配置**: `data/{customer}_template.xlsx`
2. **設定ファイル作成**:
   - セクション位置、列位置、メタデータ位置
3. **コード修正**（最小限）:
   - テンプレート選択ロジック
   - 顧客固有のメタデータ処理（必要な場合）
4. **テスト**:
   - 既存顧客（Mizuno）の機能が壊れていないことを確認

### 10.2 共通化のポイント

| コンポーネント | 共通化レベル | 備考 |
|----------------|-------------|------|
| 入力解析 | 完全共通 | factory_spec の形式は共通 |
| 部品マスタ | 共通 | cn_names → en_name は顧客非依存 |
| 色変換辞書 | 共通 | 色名は顧客非依存 |
| TPGコード辞書 | 共通 | TPGコードは業界標準 |
| テンプレート位置 | 顧客別 | 顧客ごとにExcel構造が異なる |
| メタデータ項目 | 顧客別（一部共通） | 顧客によって必要項目が異なる |

詳細なワークフローは [.claude/commands_plan.md](../.claude/commands_plan.md) を参照。

---

## 11. 関連ドキュメント

| ドキュメント | 説明 | 対象読者 |
|-------------|------|---------|
| [specification.md](specification.md) | 技術仕様書（本書） | 開発者 |
| [conversion_rules_mizuno.md](conversion_rules_mizuno.md) | Mizuno変換ルール | 開発者・利用者 |
| [user_manual_mac.md](user_manual_mac.md) | Mac操作マニュアル | 作業者 |
| [.claude/commands_plan.md](../.claude/commands_plan.md) | 新顧客追加ワークフロー | 開発者 |

---

## 変更履歴

| 日付 | バージョン | 変更内容 |
|------|-----------|---------|
| 2025-12-06 | 1.0 | 初版作成 |
| 2025-12-07 | 1.1 | config/ ディレクトリ導入、ConfigLoader追加 |
| 2025-12-09 | 1.2 | cn_names統合、メタデータ編集UI追加 |
| 2025-12-09 | 2.0 | マルチ顧客対応アーキテクチャに再構成、SIZE RANGE解析修正 |
| 2025-12-10 | 2.1 | Mikihouse フォーマット実装（パーサー、ジェネレーター、継続行対応） |
| 2025-12-11 | 3.0 | タブベースUI実装、出力ファイル名指定機能、材料/色フォーマット変換 |
