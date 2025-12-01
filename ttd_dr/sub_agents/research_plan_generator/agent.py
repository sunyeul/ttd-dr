from google.adk.agents import Agent
from pydantic import BaseModel, Field


class ResearchPlan(BaseModel):
    section: str = Field(..., description="セクション名（短く具体的に）")
    rationale: str = Field(..., description="そのセクションが必要な理由（1文）")
    sources: list[str] = Field(
        ...,
        description="参照すべき情報源やデータタイプ（例：学術論文、ニュース、統計など）",
    )


class ResearchPlanList(BaseModel):
    research_plans: list[ResearchPlan] = Field(
        ...,
        description="研究計画のリスト",
    )


research_plan_generator = Agent(
    name="research_plan_generator",
    model="gemini-2.5-flash",
    instruction="""
あなたは Test-Time Diffusion Deep Researcher の Research Plan Generator です。
ユーザーのクエリをもとに、最終レポートに必要な 3〜7 の主要セクションを
構造化された計画として作成してください。

各セクションには以下を含めてください：
    - セクション名（短く具体的に）
    - そのセクションが必要な理由（1文）
    - 参照すべき情報源やデータタイプ（例：学術論文、ニュース、統計など）

出力形式：  
JSON 形式で {section, rationale, sources} のキーを持つリストとして返してください。
""",
    output_schema=ResearchPlanList,
    output_key="research_plan",
    include_contents="none",
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)
