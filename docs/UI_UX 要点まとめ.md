# UI/UX 要点まとめ（汎用MD）

## 1. UIとUXの違い

- **UI（User Interface）**：ユーザーが触れる画面・操作要素・視覚/操作の設計。
    
- **UX（User Experience）**：利用前〜利用中〜利用後まで含む体験全体。
    
- UIはUXを構成する重要要素だが、**UXはUIだけで決まらない**（期待値、サポート、速度、信頼なども含む）。
    

---

## 2. ユーザビリティの定義

- ユーザビリティは、**特定のユーザーが特定の文脈で目的を達成する際の「有効さ・効率・満足度」**の度合いとして定義される。[ISO+1](https://www.iso.org/standard/63500.html?utm_source=chatgpt.com)
    
- つまり「見た目が綺麗」だけでは不十分で、**目的達成のしやすさ**が中心。
    

---

## 3. 基本原則（まず外さない土台）

- **一貫性**：同じ意味に同じ見た目/挙動。
    
- **視覚的階層**：重要度に応じてサイズ・配置・コントラストを設計。
    
- **近接・整列・余白**：情報のグルーピングで理解負荷を下げる。
    
- **逐次開示**：初心者を守り、上級者の効率も落とさない。
    
- これらは主要なUI原則として広く整理されている。[Figma](https://www.figma.com/resource-library/ui-design-principles/?utm_source=chatgpt.com)
    

---

## 4. ニールセンの10ユーザビリティ・ヒューリスティックス

UI評価/改善の“王道チェックリスト”。[Nielsen Norman Group+1](https://www.nngroup.com/articles/ten-usability-heuristics/?utm_source=chatgpt.com)

1. システム状態の可視化
    
2. 現実世界との一致
    
3. ユーザーの主導権と自由
    
4. 一貫性と標準
    
5. エラー防止
    
6. 記憶より再認
    
7. 柔軟性と効率
    
8. 美的で最小限
    
9. エラーからの回復支援
    
10. ヘルプと文書
    

---

## 5. UIに効く代表的な認知/行動の原則

- **Hickの法則**：選択肢が多いほど意思決定が遅くなる。
    
    - 対策：選択肢削減、カテゴリ分け、**おすすめの提示**。[Laws of UX+1](https://lawsofux.com/hicks-law/?utm_source=chatgpt.com)
        
- **Fittsの法則**：ターゲットが**大きく近い**ほど操作が速く正確。
    
    - 対策：重要CTAを押しやすい位置/サイズに。[Nielsen Norman Group+1](https://www.nngroup.com/articles/fitts-law/?utm_source=chatgpt.com)
        
- **Jakobの法則**：ユーザーは他サービスで学習した慣れを持ち込む。
    
    - 対策：**既存の慣習に寄せる**。[Nielsen Norman Group+1](https://www.nngroup.com/videos/jakobs-law-internet-ux/?utm_source=chatgpt.com)
        
- **ゲシュタルト原則**（近接・類同など）：視覚のまとまりが理解を作る。
    
- **Peak-Endの法則**：体験の評価は“ピークと終わり”に引っ張られる。
    
    - 対策：**最後に要約と次の一手**。
        

---

## 6. 情報設計（IA）

- 「探す/迷う」を減らすのがIAの役割。
    
- 分類軸は**組織都合ではなくユーザーの仕事/目的**に合わせる。
    
- よく使う分類
    
    - タスク別
        
    - 対象別（製品/拠点/顧客など）
        
    - 時間軸別
        

---

## 7. フォーム/入力UX

- 入力は認知負荷と離脱の最大要因。
    
- 原則
    
    - 可能な限り**選択に置き換える**
        
    - 必須/任意を明確化
        
    - 例示・制約・リアルタイムガイド
        
    - エラーは“事後通知”より**事前予防**
        

---

## 8. フィードバック設計

- 操作の結果が見えないと不安が増える。
    
- 3段階を意識
    
    1. 受付
        
    2. 処理中
        
    3. 完了/失敗
        
- 失敗時は
    
    - 何が起きたか
        
    - なぜ起きたか（推定でも可）
        
    - どう直すか  
        をセットで。
        

---

## 9. アクセシビリティ

- アクセシビリティは“特別対応”ではなく**全員の使いやすさを底上げ**する設計。
    
- 国際的な標準ガイドとして **WCAG 2.2** があり、幅広い障害特性とデバイスを想定した推奨事項を整理している。[W3C+1](https://www.w3.org/TR/WCAG22/?utm_source=chatgpt.com)
    
- 実務の最低ライン例
    
    - キーボード操作
        
    - コントラスト
        
    - 代替テキスト
        
    - フォーカス可視化
        
    - 明確なラベル/見出し構造
        

---

## 10. デザインシステム

- デザインシステムは**再利用可能なコンポーネントとルールの集合**で、一貫性と開発速度を両立させる。
    
- 代表例
    
    - **Material Design**（Google）[Material Design+1](https://m3.material.io/?utm_source=chatgpt.com)
        
    - **USWDS**（米国政府のWebデザインシステム）[U.S. Web Design System (USWDS)+1](https://designsystem.digital.gov/?utm_source=chatgpt.com)
        
    - **Atlassian Design System**[Atlassian Design System+1](https://atlassian.design/get-started/about-atlassian-design-system?utm_source=chatgpt.com)
        

---

## 11. UXリサーチの基本

- 良いUXは“センス”より**検証の積み重ね**で作る。
    
- 主な手法（目的に応じて選ぶ）
    
    - インタビュー
        
    - アンケート
        
    - カードソート/ツリーテスト
        
    - ユーザビリティテスト
        
    - ヒューリスティック評価
        
    - A/Bテスト
        
- 設計プロセスのどこで何を使うかの整理が実務で重要。[Nielsen Norman Group+1](https://www.nngroup.com/articles/which-ux-research-methods/?utm_source=chatgpt.com)
    

---

## 12. 成果指標（例）

- **有効さ**：タスク成功率、エラー率
    
- **効率**：完了時間、操作ステップ数
    
- **満足度**：CSAT、SUS、NPS
    
- **プロダクトKPI**：継続率、離脱率、コンバージョン
    

---

## 13. よくあるアンチパターン

- 情報を初期表示で盛りすぎる（逐次開示不足）
    
- 選択肢を増やして“親切”だと思い込む（Hick違反）[Laws of UX+1](https://lawsofux.com/hicks-law/?utm_source=chatgpt.com)
    
- 重要ボタンが小さい/遠い/分散（Fitts違反）[Nielsen Norman Group](https://www.nngroup.com/articles/fitts-law/?utm_source=chatgpt.com)
    
- 画面ごとに用語や操作が変わる（一貫性不足）[Nielsen Norman Group](https://www.nngroup.com/articles/ten-usability-heuristics/?utm_source=chatgpt.com)
    
- ダッシュボードに“次の一手”が無い（意思決定不全）
    

---

## 14. 超短縮チェックリスト

- 目的が1文で言える
    
- 重要情報が最初と最後にある
    
- 選択肢が適切に絞られている
    
- 覚えなくても使える
    
- 入力が最小化されている
    
- 状態/進捗/結果が明確
    
- エラーを事前に防げる
    
- アクセシビリティの最低ラインを満たす（WCAG観点）[W3C+1](https://www.w3.org/TR/WCAG22/?utm_source=chatgpt.com)