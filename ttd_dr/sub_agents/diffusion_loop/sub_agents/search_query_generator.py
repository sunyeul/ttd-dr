from google.adk.agents import Agent, ParallelAgent, SequentialAgent
from google.adk.agents.callback_context import CallbackContext
from google.adk.models import LlmResponse
from pydantic import BaseModel, Field

# No. of initial search query states
NO_OF_INITIAL_SEARCH_QUERY_STATES = 3


class InitialSearchQuery(BaseModel):
    question_text: str = Field(..., description="検索クエリ（20語以内）")
    rationale: str = Field(..., description="どの部分を更新・補強するかの説明（1文）")


class MergedSearchQuery(BaseModel):
    merged_query: str = Field(..., description="統合された検索質問（メイン1問）")
    sub_queries: list[str] = Field(..., description="補助質問（サブ質問）")
    rationale: str = Field(..., description="なぜこの質問が最も有効か（100字以内）")


def before_agent_callback(callback_context: CallbackContext) -> None:
    """エージェント実行前に session.state を初期化するコールバック。"""
    state = callback_context.state
    if "all_qa_pairs" not in state:
        state["all_qa_pairs"] = []
    if "initial_search_queries" not in state:
        state["initial_search_queries"] = []


def after_model_callback(
    callback_context: CallbackContext, llm_response: LlmResponse
) -> None:
    """エージェント実行後に session.state を更新するコールバック。"""
    state = callback_context.state
    response = llm_response.content.parts[0].text
    if response:
        initial_search_queries = state["initial_search_queries"]
        initial_search_queries.append(response)
        state["initial_search_queries"] = initial_search_queries


def generate_initial_search_query(n: str) -> Agent:
    return Agent(
        name=f"initial_search_query_generator_{n}",
        model="gemini-2.5-flash",
        instruction="""
あなたは拡散ループ内の Search Query Generator です。
現在のドラフト {current_report_draft} の情報ギャップを特定し、
リサーチ計画 {research_plan} とこれまでの質問・回答履歴 {all_qa_pairs} を考慮して、
最も重要な知識の空白を埋めるための検索質問を1つ生成してください。

出力形式(JSON)：
{
    "question_text": "検索クエリ（20語以内）",
    "rationale": "どの部分を更新・補強するかの説明（1文）"
}
""",
        output_schema=InitialSearchQuery,
        after_model_callback=after_model_callback,  # initial_search_queries に検索質問を追加
        include_contents="none",
        disallow_transfer_to_parent=True,
        disallow_transfer_to_peers=True,
    )


initial_search_query_generators = ParallelAgent(
    name="initial_search_query_generator",
    sub_agents=[
        generate_initial_search_query(n)
        for n in range(NO_OF_INITIAL_SEARCH_QUERY_STATES)
    ],
)

search_query_merger = Agent(
    name="search_query_merger",
    model="gemini-2.5-flash",
    instruction="""
あなたは Self-Evolution プロセスの「Cross-Over」ステップを担当する Search-Query-Merger です。
以下に複数の検索質問候補が与えられています：
{initial_search_queries}

これらの質問群は、それぞれ異なる観点や焦点を持っています。
あなたの目的は、これらを統合し、
「新規性」「明確さ」「計画との整合性」を最大化する最良の検索質問を1つ生成することです。

手順：
1. 各候補の焦点（rationale）を比較し、重複・不足を整理する。
2. 互いに補完し合う観点を組み合わせて、最も網羅的で明確な1問を構成する。
3. もし複数の重要な側面がある場合は、サブ質問を2〜3個まで列挙する。

出力形式（JSON）：
{
    "merged_query": "統合された検索質問（メイン1問）",
    "sub_queries": ["補助質問1", "補助質問2"],
    "rationale": "なぜこの質問が最も有効か（100字以内）"
}
""",
    output_schema=MergedSearchQuery,
    output_key="merged_search_query",
    include_contents="none",
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)

search_query_generator = SequentialAgent(
    name="search_query_generator",
    sub_agents=[initial_search_query_generators, search_query_merger],
    before_agent_callback=before_agent_callback,  # initial_search_queries, all_qa_pairs を初期化
)
