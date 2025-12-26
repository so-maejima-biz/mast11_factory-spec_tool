# Factory Spec → Mizuno Format 変換ルール仕様書

> **顧客固有ドキュメント**: 本書は **Mizuno** 専用の変換ルールです。
> **Mikihouse** フォーマットについては [specification.md](specification.md) のセクション5を参照してください。
> 全体アーキテクチャについては [specification.md](specification.md) を参照。

## 概要

本ドキュメントは、中国語工場仕様書（factory_spec.xlsx）からミズノ標準フォーマット（mizuno_generated.xlsx）への変換ルールを定義します。

---

## 1. ファイル構成

### ディレクトリ構造
```
project/
├── config/                      # 編集可能な設定ファイル ★作業者が編集
│   ├── parts_master.json        # 部品マスタ（中国語名、英語名、セクション、UOM）
│   ├── color_mapping.json       # 色変換辞書
│   ├── tpg_codes.json           # TPGコード→色名辞書
│   └── supplier_mapping.json    # サプライヤー名変換辞書
├── data/                        # 入力ファイル
│   ├── factory_spec.xlsx        # 変換元（中国語工場仕様書）
│   └── sample_format.xlsx       # 出力テンプレート
└── outputs/                     # 生成ファイル
    ├── mizuno_generated.xlsx    # 生成結果
    └── unknown_parts_report.json # 未知部品レポート
```

### 入力ファイル（data/）
| ファイル名 | 説明 |
|-----------|------|
| factory_spec.xlsx | 中国語工場仕様書（Sheet2を使用） |
| sample_format.xlsx | 出力テンプレート |

### 設定ファイル（config/）★作業者が編集するファイル
| ファイル名 | 説明 | 編集タイミング |
|-----------|------|---------------|
| parts_master.json | 部品マスタ（中国語名、英語名、セクション、UOM統合） | 未知部品が出た時 |
| color_mapping.json | 色変換辞書 | 新しい色が出た時 |
| tpg_codes.json | TPGコード→色名辞書 | 新しいTPGコードが出た時 |
| supplier_mapping.json | サプライヤー名変換辞書 | 新しいサプライヤーが出た時 |

### 出力ファイル（outputs/）
| ファイル名 | 説明 |
|-----------|------|
| mizuno_generated.xlsx | Mizuno 生成結果（色別シート） |
| mikihouse_generated.xlsx | Mikihouse 生成結果 |
| unknown_parts_report.json | 未知部品レポート |

---

## 2. シート生成ルール

### シート名
```
シート名 = 樣品編號 + 樣品顏色
例: F605 + A001 = F605A001
```

### シート数
factory_spec の「樣品顏色」の数だけシートを生成

---

## 3. ヘッダ項目の対応表

### メタデータ部分（Row 3-7）

v2.0からUI上でメタデータを編集可能になりました。以下の項目は変換前にユーザーが確認・編集できます。

| 新規ファイル項目 | 元ファイル項目 | 取得方法 | UI編集 | 備考 |
|-----------------|---------------|----------|--------|------|
| SEASON (C3) | − | デフォルト値 | ○ | デフォルト: "26SS" |
| CATEGORY (F3) | − | ユーザー入力 | ○ | 手動入力必須 |
| SAMPLE SIZE (J3) | 樣品SIZE | ラベル検索 | ○ | "#" を除去、小数点第一位まで表示（例: 27.0） |
| CUSTOMER (C4) | 客戶 | ラベル検索 | ○ | デフォルト: "MIZUNO" |
| NICKNAME (F4) | − | ユーザー入力 | ○ | 手動入力必須 |
| SIZE RANGE (J4) | 樣品SIZE | 括弧内抽出 | ○ | SAMPLE SIZEの括弧内から取得（例: 25.0-29.0） |
| PLAN NO. (F5) | 樣品編號 + 樣品顏色 | 結合 | ○（プレフィックス） | シート名と同じ、色コードは自動付加 |
| COUNTRY (C6) | − | デフォルト値 | ○ | デフォルト: "VIETNAM" |
| GENDER (F6) | − | ユーザー選択 | ○ | 選択肢: MEN'S, WOMEN'S, UNISEX, JUNIOR, KIDS, INFANT |
| FACTORY (C7) | − | デフォルト値 | ○ | デフォルト: "MEC" |
| ITEM NO. (F7) | − | **手動入力** | × | 自動生成不可 |
| LAST (J7) | 楦頭編號 | ラベル検索 | ○ | ファイルから自動取得 |

### メタデータの自動取得ルール

1. **SAMPLE SIZE と SIZE RANGE の解析**
   - 入力例: `#27.0(25.0-29.0)`
   - SAMPLE SIZE: `27.0`（# を除去、括弧内を除外、小数点第一位まで）
   - SIZE RANGE: `25.0-29.0`（括弧内を抽出）

2. **PLAN NO. の構成**
   - プレフィックス（樣品編號）+ 色コード（樣品顏色）
   - 例: `F605` + `A001` = `F605A001`

---

## 4. 部品表の対応表

### セクション構成

| セクション | 新規ファイル行範囲 | 説明 |
|-----------|------------------|------|
| A: UPPER | Row 11-43 | 上部材料 |
| B: BOTTOM | Row 48-54 | 底部材料（Mold No.あり） |
| C: SUNDRIES | Row 60-61 | その他 |

### 部品項目の対応

| 新規ファイル列 | 元ファイル列 | 変換ルール |
|--------------|-------------|-----------|
| A列（No.） | NO | Parts Master の order を使用 |
| B列（PARTS） | − | Parts Master の en_name を使用 |
| D列（MATERIAL） | 材料 | **色に対応する行の材料のみ使用**（下記参照） |
| G列（COLOR） | 色別列（A001等） | 色変換辞書を参照 |
| H列（COLOR No.） | 色別列（A001等） | TPGコード抽出・フォーマット |
| I列（SUPPLIER） | 廠商 | サプライヤー変換辞書を参照 |
| J列（UOM） | − | Parts Master の uom を使用 |

### 未確定部品の処理

`config/parts_master.json` にない部品は、シート末尾に「未確定部品」セクションとして出力されます。

#### 出力形式
```
【未確定部品（要確認）】
No.  PARTS原文    PLAN NO.    備考
1    新部品名     F605A001    config/parts_master.json に追加してください
```

#### 対応方法
1. 未確定部品を確認
2. `config/parts_master.json` に部品を追加（cn_names, en_name, section, uom を指定）
3. 再度変換を実行

---

## 5. 材料（MATERIAL）の対応ルール

### 基本ルール
**色情報がある行の材料のみを使用する**

### 例：部品1（鞋頭/TOE CAP）

#### 元ファイル（factory_spec.xlsx）
| 行 | NO | 材料 | A001 | A002 | A004 | A005 | A006 |
|----|----|----|------|------|------|------|------|
| 2 | 1 | BDM纹PU... | 黑 | 黑 | 19-4024TPG | (空) | (空) |
| 3 | (空) | B98纹PU... | (空) | (空) | (空) | 银877C | 11-0602TPG |

#### 変換結果
| シート | 使用する材料 |
|--------|------------|
| F605A001 | BDM纹PU...（Row 2の材料） |
| F605A002 | BDM纹PU...（Row 2の材料） |
| F605A004 | BDM纹PU...（Row 2の材料） |
| F605A005 | B98纹PU...（Row 3の材料） |
| F605A006 | B98纹PU...（Row 3の材料） |

### ルール
1. 各行で色情報がある場合、その色にその行の材料を紐付ける
2. 色情報がない行の材料は、その色のシートには記載しない
3. 複数行に色情報がある場合、最初に見つかった行の材料を使用

---

## 6. 部品名（PARTS）の対応表

### CN-EN 変換辞書

| 元ファイル（中文名称） | 新規ファイル（PARTS） | セクション |
|---------------------|---------------------|-----------|
| 鞋頭 | TOE CAP | UPPER |
| 挡泥片外 | MUDGUARD (OUT) | UPPER |
| 挡泥片内 | MUDGUARD (IN) | UPPER |
| 後上片 | BACK STAY | UPPER |
| 中眼套 | EYESTAY (MIDDLE) | UPPER |
| 后眼套 | EYESTAY (BACK) | UPPER |
| 眼套 | EYESTAY (FRONT) | UPPER |
| 鞋頭鉓内 | TOE CAP DECORATION (IN) | UPPER |
| 鞋頭鉓外 | TOE CAP DECORATION (OUT) | UPPER |
| 后套内 | OUTSIDE COUNTER-1 (IN) | UPPER |
| 后套外 | OUTSIDE COUNTER-1 (OUT) | UPPER |
| 鞋面鉓内 | VAMP DECORATION (IN) | UPPER |
| 鞋面鉓外 | VAMP DECORATION (OUT) | UPPER |
| 眼套鉓 | EYESTAY DECORATION | UPPER |
| 后套鉓 | OUTSIDE COUNTER-2 | UPPER |
| 鞋身饰 | RB LINE | UPPER |
| 鞋面 | VAMP&QUARTER | UPPER |
| 舌面 | TONGUE | UPPER |
| 眼套补强 | EYESTAY DOUBLER | UPPER |
| 鞋身鉓补强 | RB LINE REINFORCEMENT | UPPER |
| 领口补强内 | COLLAR REINFORCEMENT (IN) | UPPER |
| 领口补强外 | COLLAR REINFORCEMENT (OUT) | UPPER |
| 鞋舌织标 | TONGUE LABLE | UPPER |
| 舌裡 | TONGUE LINING | UPPER |
| 后里 | PADDING | UPPER |
| 前里 | VAMP LINING | UPPER |
| 防水條 | SEAM REINFORCEMENT | UPPER |
| 舌穿带 | SHOE LACE HOLDER | UPPER |
| 鞋帶 | SHOE LACE | UPPER |
| 前襯 | TOE PUFF | UPPER |
| 挡泥片补强 | MUDGUARD REINFORCEMENT | UPPER |
| 后襯 | COUNTER | UPPER |
| 滾口棉 | COLLAR PAD | UPPER |
| 中底 | MIDSOLE | BOTTOM |
| 中底填腹 | WAVE EVA | BOTTOM |
| 大底 | OUTSOLE | BOTTOM |
| 鞋墊 | SOCK | BOTTOM |
| 鞋墊商標 | SOCK MARK | BOTTOM |
| 中底布 | INSOLE | BOTTOM |
| 鞋墊腳跟裡 | PREVENTS SOCK FROM FLOATING | BOTTOM |
| 鞋面車線 | SEWING THREAD | SUNDRIES |
| 產地標 | ITEM LABEL | SUNDRIES |

---

## 7. 色（COLOR）の変換ルール

### 色変換辞書

| 元ファイル（色） | 新規ファイル（COLOR） | COLOR No. |
|----------------|---------------------|-----------|
| 黑 | BLACK | − |
| 黒 | BLACK | − |
| 白 | WHITE | WHITE |
| 灰 | GRAY | − |
| 银 | SILVER | − |
| 银877C | SILVER | 877 C |
| 877C | SILVER | 877 C |
| 浓银 | DARK SILVER | − |
| 透明 | TRANSPARENT | − |
| 配面色 | COLOR MATCH | − |
| 蓝 | BLUE | − |
| 藍 | BLUE | − |
| 浅青 | PALE BLUE | − |
| 淺青 | PALE BLUE | − |

### TPG/TCX/TPX コードの処理

1. **抽出**: `19-4024TPG` のようなパターンを検出
2. **フォーマット**: `19-4024TPG` → `19-4024 TPG`（スペース挿入）
3. **色名変換**: `config/tpg_codes.json` から色名を取得

### TPGコード → 色名 変換表（主要なもの）

| コード | 色名（COLOR） |
|--------|-------------|
| 11-0602 | SNOW WHITE |
| 14-4202 | HARBOR MIST |
| 14-4203 | VAPOR BLUE |
| 16-3802 | ASH |
| 17-0000 | FROST GRAY |
| 17-1330 | LION |
| 18-4006 | QUIET SHADE |
| 19-0201 | ASPHALT |
| 19-3910 | IRON GATE |
| 19-4024 | DRESS BLUES |
| 19-5408 | BISTRO GREEN |
| 19-1543 | BRICK RED |

※ 完全なリストは `config/tpg_codes.json` を参照

### 複合色の処理

| パターン | 処理 |
|---------|------|
| `黑+白+黑` | `BLACK + WHITE + BLACK` |
| `白/黒/蓝` | `WHITE/BLACK/BLUE` |

---

## 8. Mold No. の対応ルール

### BOTTOM セクションのみ

| 新規ファイル部品 | 元ファイル項目 | 変換ルール |
|----------------|--------------|-----------|
| MIDSOLE | EVA模編號 | ハイフン除去（MF-128MEC → MF128MEC） |
| WAVE EVA | EVA模編號 | ハイフン除去 |
| OUTSOLE | RB模編號 | ハイフン除去 |

---

## 9. 未実装項目（TODO）

### TODO-1: 材料表記の正規化

#### 現状
```
生成値: 1.2mm BDM纹PU Y3U基布 抗虹吸 c0无氟配方
正解例: 1.2mm BDM紋 PU 抗虹吸 C0
```

#### 必要な変換
| 変換前 | 変換後 | 備考 |
|--------|--------|------|
| 纹 | 紋 | 簡体字→日本語 |
| c0 | C0 | 小文字→大文字 |
| Y3U基布 | (削除) | 不要情報の除去 |
| 无氟配方 | (削除) | 不要情報の除去 |

### TODO-2: サプライヤー名の変換 ✓ 実装済

#### 実装状況
`config/supplier_mapping.json` で変換辞書を管理

```json
{
  "南亚": "南亜",
  "盈鑫": "盈鑫",
  "联豪": "联豪",
  "佳洋": "佳洋"
}
```

**運用**: 新しいサプライヤーが出た場合は `config/supplier_mapping.json` に追加

### TODO-3: 加工情報（PUNCHING等）の追加

#### 現状
```
生成値: 1.2mm BDM紋 PU 抗虹吸 C0
正解例: 1.2mm BDM紋 PU 抗虹吸 C0 (PUNCHING Φ1.20/8x2)
```

#### 問題点
- factory_spec.xlsx に PUNCHING 情報が含まれていない
- **自動化不可能** - 別途データソースまたは手動入力が必要

---

## 10. 運用フロー

```
1. factory_spec.xlsx を用意
    ↓
2. ツールでファイルを読み込む
    ↓
3. メタデータを確認・編集 ★NEW
   → SEASON, CATEGORY, NICKNAME, GENDER 等を入力
   → SAMPLE SIZE, SIZE RANGE, LAST は自動取得済み
    ↓
4. 変換を実行
    ↓
5. unknown_parts_report.json を確認
   → 未知部品があれば config/parts_master.json に追加
   → 未知の色があれば config/color_mapping.json に追加
   → 新しいTPGコードがあれば config/tpg_codes.json に追加
   → 新しいサプライヤーがあれば config/supplier_mapping.json に追加
    ↓
6. mizuno_generated.xlsx を確認
   → TODO項目は手動で修正
    ↓
7. 納品
```

### 設定ファイルの編集例

#### config/parts_master.json に部品を追加
```json
{
  "parts": [
    {
      "cn_names": ["既存の部品"],
      "en_name": "EXISTING PART",
      "section": "UPPER",
      "uom": "Y"
    },
    {
      "cn_names": ["新しい部品", "別表記も可"],
      "en_name": "NEW PART",
      "section": "UPPER",
      "uom": "Y"
    }
  ]
}
```

#### config/color_mapping.json に色を追加
```json
{
  "既存の色": {"en": "EXISTING COLOR", "color_no": null},
  "新しい色": {"en": "NEW COLOR", "color_no": null}
}
```

#### config/tpg_codes.json にTPGコードを追加
```json
{
  "19-4024": "DRESS BLUES",
  "新しいコード": "新しい色名"
}
```

---

## 変更履歴

| 日付 | バージョン | 変更内容 |
|------|-----------|---------|
| 2025-12-06 | 1.0 | 初版作成 |
| 2025-12-06 | 1.1 | config/ ディレクトリ導入、設定ファイル分離 |
| 2025-12-06 | 1.2 | 未確定部品セクション追加（シート末尾に出力） |
| 2025-12-07 | 1.3 | リファクタリング: ConfigLoader導入、差分検証機能削除（config/が正とするため不要） |
| 2025-12-09 | 1.4 | cn_en_mapping.jsonをparts_master.jsonに統合（cn_names配列で表記揺れ対応） |
| 2025-12-09 | 2.0 | メタデータ編集機能追加、TPGコード辞書対応、配色名管理UI追加 |
| 2025-12-11 | 2.1 | Mikihouse対応に伴い出力ファイルリスト更新、ドキュメント参照先追加 |
