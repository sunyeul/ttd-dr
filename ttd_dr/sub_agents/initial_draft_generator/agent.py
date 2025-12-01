from google.adk.agents import Agent

initial_draft_generator = Agent(
    name="initial_draft_generator",
    model="gemini-2.5-flash",  # "gemini-2.5-pro",
    instruction="ユーザーの質問に対して、非常に簡潔な初期レポートの草案を作成してください。",
    output_key="current_report_draft",
    include_contents="none",
)
