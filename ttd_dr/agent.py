from google.adk.agents import ParallelAgent, SequentialAgent

from .sub_agents import (
    diffusion_loop,
    final_report_generator,
    initial_draft_generator,
    research_plan_generator,
)

root_agent = SequentialAgent(
    name="self_evolving_research_agent",
    description="自己進化と拡散ループを通じて高品質なリサーチレポートを生成するエージェント",
    sub_agents=[
        ParallelAgent(
            name="initial_draft_and_research_plan_generator",
            sub_agents=[
                initial_draft_generator,  # 拡散ループのための初期ドラフトを作成
                research_plan_generator,
            ],
        ),
        diffusion_loop,
        final_report_generator,
    ],
)
