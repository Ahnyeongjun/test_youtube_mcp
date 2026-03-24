import os
from agents.mcp import MCPServerSse, MCPServerStdio
from agents import Agent, Runner
from dotenv import load_dotenv

from app.schemas.schemas import SearchRequest, SearchResponse

load_dotenv()

MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8071/sse")
MCP_SERVER_STDIO = os.getenv("MCP_SERVER_STDIO", "")  # e.g. "python -m app.search.server"

_INSTRUCTIONS = """find_opposite_videos 툴을 호출하고, 반환된 목록을 results 필드에 담아 반환해.
각 항목은 video_id, title, opposition_score를 포함해야 해."""


def _get_mcp_server():
    if MCP_SERVER_STDIO:
        cmd, *args = MCP_SERVER_STDIO.split()
        return MCPServerStdio(name="youtube_search_mcp_server", params={"command": cmd, "args": args})
    return MCPServerSse(name="youtube_search_mcp_server", params={"url": MCP_SERVER_URL})


async def find_opposite_videos(request: SearchRequest) -> SearchResponse:
    async with _get_mcp_server() as mcp_server:
        agent = Agent(
            name="youtube_opposite_finder",
            model="gpt-4.1-mini",
            instructions=_INSTRUCTIONS,
            mcp_servers=[mcp_server],
            output_type=SearchResponse,
        )
        result = await Runner.run(
            agent, input=f"url: {request.url}"
        )
        return result.final_output
