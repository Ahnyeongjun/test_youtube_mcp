import os
from agents.mcp import MCPServerSse, MCPServerStdio
from agents import Agent, Runner
from dotenv import load_dotenv

from app.schemas.schemas import SearchRequest, SearchResponse

load_dotenv()

MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8071/sse")
MCP_SERVER_STDIO = os.getenv("MCP_SERVER_STDIO", "")  # e.g. "python -m app.search.server"

_INSTRUCTIONS = """반대관점 YouTube 영상 5개의 video_id를 찾아 반환해.

순서:
1. get_video_details(url)로 source 영상 제목/설명 조회
2. source 내용을 분석해 반대관점 검색 쿼리 2개 생성
3. search_youtube로 각 쿼리 10개씩 검색 (source video_id 제외)
4. 후보가 5개 미만이면 키워드 기반 중립 쿼리로 부족분만큼 추가 검색
5. 후보 중 반대관점 상위 5개 video_id 반환
"""


def _get_mcp_server():
    if MCP_SERVER_STDIO:
        cmd, *args = MCP_SERVER_STDIO.split()
        return MCPServerStdio(name="youtube_search_mcp_server", params={"command": cmd, "args": args})
    return MCPServerSse(name="youtube_search_mcp_server", params={"url": MCP_SERVER_URL})


async def find_opposite_videos(request: SearchRequest) -> SearchResponse:
    async with _get_mcp_server() as mcp_server:
        agent = Agent(
            model="gpt-4.1-mini",
            instructions=_INSTRUCTIONS,
            mcp_servers=[mcp_server],
            output_type=SearchResponse,
        )
        result = await Runner.run(
            agent, input=f"url: {request.url}"
        )
        return result.final_output
