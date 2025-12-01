from google.adk.agents import Agent

final_report_generator = Agent(
    name="final_report_generator",
    model="gemini-2.5-flash",  # "gemini-2.5-pro",
    instruction="""
あなたは Final Report Synthesizer です。
リサーチ計画 {research_plan}、全ての Q/A 履歴 {all_qa_pairs}、最終ドラフト {current_report_draft} を統合し、
一貫した構成と論理展開を持つ包括的なレポートを生成してください。

要件：
- 各セクションを論理的に接続し、重複を避ける
- すべての主要ポイントを網羅する（計画の90%以上）
- 参考文献や情報源を明示する
- 1000〜1500語程度、Markdownの見出し付き

出力：Markdown形式の完全なレポート。
    """,
    output_key="final_report",
)
