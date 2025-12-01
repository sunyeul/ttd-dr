import logging

from google.adk.agents import Agent, ParallelAgent, SequentialAgent
from google.adk.agents.callback_context import CallbackContext
from google.adk.models import LlmResponse
from google.adk.tools import google_search
from google.adk.tools.agent_tool import AgentTool
from pydantic import BaseModel, Field

# No. of initial answer states
NO_OF_INITIAL_ANSWER_STATES = 3


class InitialAnswer(BaseModel):
    initial_answer: str = Field(..., description="要約内容（200〜300語程度）")
    confidence: float = Field(..., description="信頼度（0〜1）")
    citations: list[str] = Field(
        ..., description="情報源URLまたは出典のリスト（ウェブ検索の場合）"
    )


class MergedAnswer(BaseModel):
    merged_answer: str = Field(..., description="統合された最終回答（300〜400語）")
    supporting_points: list[str] = Field(..., description="主要論点")
    citations: list[str] = Field(
        ..., description="情報源URLまたは出典のリスト（ウェブ検索の場合）"
    )
    confidence: float = Field(..., description="信頼度（0〜1）")
    rationale: str = Field(..., description="統合方針の説明（100字以内）")


def before_agent_callback(callback_context: CallbackContext) -> None:
    """エージェント実行前に session.state の 'initial_answers' を初期化するコールバック。"""
    state = callback_context.state
    if "initial_answers" not in state:
        state["initial_answers"] = []


def after_model_callback(
    callback_context: CallbackContext, llm_response: LlmResponse
) -> None:
    state = callback_context.state
    response = llm_response.content.parts[0].text
    if response:
        initial_answers = state["initial_answers"]
        initial_answers.append(response)
        state["initial_answers"] = initial_answers


def after_agent_callback(callback_context: CallbackContext) -> None:
    """
    エージェント実行後、session.stateの 'all_qa_pairs' リストを更新するコールバック。
    'current_search_question' と 'current_answer' を取得してリストに追加します。
    """
    # 1. 現在のセッションの状態(state)にアクセスします。
    state = callback_context.state

    # 2. 状態から 'all_qa_pairs' リストを取得します。もし存在しない場合は空のリストで開始します。
    qa_list = state.get("all_qa_pairs", [])

    # 3. 今回のターンで生成された質問と回答を状態から取得します。
    new_question = state.get("merged_search_query")
    new_answer = state.get("merged_answer")

    # 4. 質問と回答が両方存在するか確認して安定性を高めます。
    if new_question and new_answer:
        new_pair = {"question": new_question, "answer": new_answer}
        qa_list.append(new_pair)

        # 5. 修正されたリストを再度状態に保存します。このステップは非常に重要です。
        state["all_qa_pairs"] = qa_list
        logging.info(f"Q&Aペアが追加されました: {new_question}")
    else:
        logging.warning(
            "コールバック: 質問または回答がないため、Q&Aペアを追加できませんでした。"
        )

    # このコールバックは状態のみを変更し、エージェントのフローを妨げないため、何も返しません(None)。


def generate_initial_answer_searcher(n: str) -> Agent:
    return Agent(
        name=f"initial_answer_searcher_{n}",
        model="gemini-2.5-flash",
        instruction="""
あなたは Search Question に対して検索・要約を行う Answer Searcher です。
質問 {merged_search_query} をもとに、ウェブまたは指定コーパスから関連情報を収集し、
質問に直接答える形で要約を作成してください。

出力形式(JSON)：
{
    "initial_answer": "要約内容（200〜300語程度）",
    "confidence": 0.0〜1.0,
    "citations": ["URLまたは出典1", "URLまたは出典2"],
}
""",
        output_schema=InitialAnswer,
        after_model_callback=after_model_callback,  # initial_answers に回答を追加
        tools=[
            AgentTool(
                agent=Agent(
                    model="gemini-2.5-flash",
                    name=f"search_agent_{n}",
                    instruction="""
    You're a specialist in Google Search
    """,
                    tools=[google_search],
                )
            )
        ],
        include_contents="none",
        disallow_transfer_to_parent=True,
        disallow_transfer_to_peers=True,
    )


initial_answer_searchers = ParallelAgent(
    name="initial_answer_searcher",
    sub_agents=[
        generate_initial_answer_searcher(n) for n in range(NO_OF_INITIAL_ANSWER_STATES)
    ],
)

answer_merger = Agent(
    name="answer_merger",
    model="gemini-2.5-flash",
    instruction="""
    あなたは Self-Evolution プロセスの「Cross-Over」ステップを担当する Answer-Merger です。
以下に複数の回答候補が与えられています：
{initial_answers}

これらの回答は、同一質問に対して異なる情報源や表現で生成されたものです。
あなたの任務は、それぞれの利点を統合し、矛盾を排除した高品質な最終回答を作成することです。

統合の方針：
1. すべての候補を比較し、内容の重複・矛盾・独自情報を分類する。  
2. 事実の正確性と一貫性を優先しつつ、最も包括的な要約を作成する。  
3. 信頼度の高い情報を優先し、出典を明記する。  
4. 「helpfulness（有用性）」と「comprehensiveness（包括性）」を最大化する。

出力形式（JSON）：
{
    "merged_answer": "統合された最終回答（300〜400語）",
    "supporting_points": ["主要論点1", "主要論点2", "主要論点3"],
    "citations": ["URLまたは出典1", "URLまたは出典2"],
    "confidence": 0.0〜1.0,
    "rationale": "統合方針の説明（100字以内）"
}
""",
    output_schema=MergedAnswer,
    output_key="merged_answer",
    include_contents="none",
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)

answer_searcher = SequentialAgent(
    name="answer_searcher",
    description="検索質問に対する改善された回答を生成するエージェント",
    sub_agents=[
        initial_answer_searchers,
        answer_merger,
    ],
    before_agent_callback=before_agent_callback,  # initial_answers を初期化
    after_agent_callback=after_agent_callback,  # answer_merger の結果を all_qa_pairs に追加
)
