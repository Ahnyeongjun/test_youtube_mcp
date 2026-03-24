import os
from agents import Agent, Runner, ModelSettings
from agents.mcp import MCPServerSse
from dotenv import load_dotenv

from app.schemas.schemas import SearchRequest, SearchResponse

load_dotenv()

MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8071/sse")

INSTRUCTION = """
당신은 YouTube에서 특정 영상의 반대관점을 가진 영상을 찾는 전문가입니다.

작업 순서:
1. get_video_details 도구로 원본 영상의 제목과 설명을 조회
2. 내용을 분석해 핵심 주장과 논조를 파악
3. search_youtube 도구로 반대관점 영상 탐색 (최대 5회 시도)
   - 반대/비판/반론 키워드를 조합해 쿼리 생성
   - 매 검색마다 다른 쿼리 시도
   - exclude_ids에 원본 video_id + 이전 검색에서 이미 본 video_id를 모두 전달
4. 원본 video_id는 결과에서 반드시 제외
5. 반드시 5개 이상의 video_id를 반환
   - 반대관점 영상 우선
   - 반대관점이 부족하면 비슷한 관점의 관련 영상으로 채워서 반드시 5개 맞춤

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

        prompt = f"다음 YouTube 영상의 반대관점 영상을 찾아주세요: {request.url}"

        result = await Runner.run(agent, input=prompt)
        return result.final_output
