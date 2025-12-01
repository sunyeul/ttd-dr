from google.adk.agents import Agent

draft_denoiser = Agent(
    name="draft_denoiser",
    model="gemini-2.5-flash",  # "gemini-2.5-pro",
    instruction="""
あなたは Denoising-with-Retrieval ループの Draft Denoiser です。
現在のドラフト {current_report_draft} と検索質問・回答履歴 {all_qa_pairs} を用いて、
以下の3点を行ってください：

- 新情報を適切な位置に統合し、内容を拡充する  
- 不正確または重複した記述を削除する  
- まだ不明な点がある場合は「未解決項目」として明示する  

出力：修正版の完全なドラフトを Markdown 形式で返してください。
""",
    output_key="current_report_draft",  # 状態を上書き
    include_contents="none",
)
