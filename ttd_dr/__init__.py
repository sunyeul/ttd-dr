from google.adk.agents import Agent

initial_draft_generator = Agent(
    name="initial_draft_generator",
    instruction="ユーザーの質問に対して、非常に簡単な初期レポートのドラフトを作成してください。",
    output_key="current_report_draft",
)
