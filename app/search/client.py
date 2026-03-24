import os
from agents.mcp import MCPServerSse
from agents import Agent, Runner
from dotenv import load_dotenv

from app.schemas.schemas import SearchRequest, SearchResponse

load_dotenv()

MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8071/sse")


async def find_opposite_videos(request: SearchRequest) -> SearchResponse:
    async with MCPServerSse(
        name="youtube_search_mcp_server",
        params={"url": MCP_SERVER_URL},
    ) as mcp_server:
        agent = Agent(
            model="gpt-4.1-mini",
            instructions="find_opposite_videos 툴을 호출하고 반환된 video_id 목록을 그대로 반환해.",
            mcp_servers=[mcp_server],
            output_type=SearchResponse,
        )
        result = await Runner.run(
            agent, input=f"find_opposite_videos: {request.url}"
        )
        return result.final_output
