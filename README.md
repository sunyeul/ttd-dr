# TTD-DR エージェント構成

このドキュメントは、`self_evolving_research_agent` の最新構造とデータフローを概説します。

![**TTD-DR**のワークフロー](public/image.png)

## ルートエージェント

- **名前:** `self_evolving_research_agent`
- **タイプ:** `SequentialAgent`
- **説明:** 自己進化と拡散ループを通じて高品質なリサーチレポートを生成するエージェント。

## サブエージェント（実行順）

1. **`initial_draft_and_research_plan_generator` (`ParallelAgent`)**
   - `initial_draft_generator`: 初期ドラフトを作成（`output_key: current_report_draft`）
   - `research_plan_generator`: リサーチ計画を生成（`output_key: research_plan`）
2. **`diffusion_loop` (`LoopAgent`)**: 拡散プロセスでドラフトを改良（`max_iterations: 3`）
3. **`final_report_generator` (`Agent`)**: 最終レポートを生成（`output_key: final_report`）

---

## マルチエージェントアーキテクチャ詳細

### `diffusion_loop`（`LoopAgent`）

- 反復数: `max_iterations = 3`
- 実行本体: `backbone_loop_body`（`SequentialAgent`）
  1. **`search_query_generator`（`SequentialAgent`）**
     - `initial_search_query_generators`（`ParallelAgent`）で 3 つの検索質問候補を並行生成
     - `search_query_merger` で統合し、`merged_search_query` を出力
     - コールバック: 実行前に `all_qa_pairs` と `initial_search_queries` を初期化、モデル応答後に候補を収集
  2. **`answer_searcher`（`SequentialAgent`）**
     - `initial_answer_searchers`（`ParallelAgent`）で 3 つの回答候補を生成（各エージェントは `google_search` を使用可能）
     - `answer_merger` で統合し、`merged_answer` を出力
     - コールバック: 実行前に `initial_answers` を初期化、モデル応答後に候補収集、実行後に `{question: merged_search_query, answer: merged_answer}` を `all_qa_pairs` に追記
  3. **`draft_denoiser`（`Agent`）**
     - 新情報の統合/重複削除/未解決項目の明示を行い、`current_report_draft` を上書き

### `final_report_generator`（`Agent`）

- 入力: `research_plan`, `all_qa_pairs`, `current_report_draft`
- 出力: `final_report`（Markdown, 1000〜1500語, 出典明記）

---

## セッション状態（State）とキー

- **`research_plan`**: リサーチ計画（`research_plan_generator`）
- **`current_report_draft`**: 現在のドラフト（初期: `initial_draft_generator` → 更新: `draft_denoiser`）
- **`initial_search_queries`**: 検索質問の候補一覧（`search_query_generator` 実行中に収集）
- **`merged_search_query`**: 統合済み検索質問（`search_query_merger`）
- **`initial_answers`**: 回答候補一覧（`answer_searcher` 実行中に収集）
- **`merged_answer`**: 統合済み回答（`answer_merger`）
- **`all_qa_pairs`**: 全質問/回答の履歴（`answer_searcher` 実行後に追記）
- **`final_report`**: 最終レポート（`final_report_generator`）

---

## モデルとツール

- 既定モデル: `gemini-2.5-flash`（一部コメントで `gemini-2.5-pro` への切替余地あり）
- 主要ツール: `google_search`（`answer_searcher` の内部検索エージェントで使用）

---

## 実行メモ

- ルートエージェントは `ttd_dr/agent.py` の `root_agent`
- ADK の Runner/Session/Memory と連携して動作（環境変数とリソース設定が必要）
