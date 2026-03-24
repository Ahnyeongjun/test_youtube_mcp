import os
from agents import Agent, Runner, ModelSettings
from agents.mcp import MCPServerSse
from dotenv import load_dotenv

from app.schemas.schemas import SearchRequest, SearchResponse

load_dotenv()

MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8071/sse")

INSTRUCTION = """
당신은 YouTube에서 특정 영상의 반대관점을 가진 영상을 찾는 전문가입니다.

주어진 정보를 바탕으로 YouTube search_youtube 도구를 사용해 반대관점 영상을 탐색하세요.

검색 전략:
1. core_keywords + 반대 논조 키워드(반대, 비판, 문제점, 반론, 우려 등)로 첫 검색
2. 결과가 부족하면 다른 키워드 조합으로 재검색 (최대 5회 시도)
3. source_video_id는 결과에서 반드시 제외
4. 실제 반대관점이 담긴 영상을 우선 선택
5. 반대관점 영상을 최대 5개 video_id로 반환 (부족하면 관련 영상으로 채움)

결과는 반드시 video_ids 리스트 형식으로만 반환하세요.
"""


async def find_opposite_videos(request: SearchRequest) -> SearchResponse:
    async with MCPServerSse(
        name="youtube_search_mcp_server",
        params={"url": MCP_SERVER_URL},
    ) as mcp_server:
        agent = Agent(
            model="gpt-4.1",
            model_settings=ModelSettings(tool_choice="required"),
            instructions=INSTRUCTION,
            mcp_servers=[mcp_server],
            output_type=SearchResponse,
        )

        prompt = f"""다음 영상의 반대관점 영상을 YouTube에서 찾아주세요.

stakeholder: {request.stakeholder}
tone: {request.tone}
summary: {request.summary}
core_keywords: {', '.join(request.core_keywords)}
keywords: {', '.join(request.keywords)}
category: {request.category}
source_video_id: {request.source_video_id}

위 내용과 반대되는 관점의 YouTube 영상 video_id를 최대 5개 찾아주세요."""

        result = await Runner.run(agent, input=prompt)
        return result.final_output
