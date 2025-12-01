from google.adk.agents import LoopAgent, SequentialAgent

from .sub_agents import (
    answer_searcher,
    draft_denoiser,
    search_query_generator,
)

backbone_loop_body = SequentialAgent(
    name="backbone_loop_body",
    sub_agents=[
        search_query_generator,
        answer_searcher,
        draft_denoiser,
    ],
)

diffusion_loop = LoopAgent(
    name="diffusion_loop",
    sub_agents=[backbone_loop_body],
    max_iterations=3,  # レポート全体を3回改善
)
