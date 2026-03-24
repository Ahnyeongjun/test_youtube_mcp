"""
YouTube 검색 MCP 서버

실행 방법:
  # 1. stdio 모드 (Claude Desktop / MCP Inspector 연동용)
  python -m app.search.server

  # 2. SSE 모드 (FastAPI Agent 연동용, :8071)
  python -m app.search.server sse

  # 3. MCP Inspector로 바로 테스트
  mcp dev app/search/server.py
"""
import sys
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from app.utils.youtube import search_youtube as _search_youtube

load_dotenv()

MCP = FastMCP(name="youtube_search_mcp_server", host="localhost", port=8071)


@MCP.tool()
async def search_youtube(query: str, max_results: int = 20) -> list[dict]:
    """YouTube에서 영상을 검색한다.

    Args:
        query: 검색 쿼리 (한국어 권장)
        max_results: 최대 결과 수 (기본값 20, 최대 50)

    Returns:
        video_id, title, description을 담은 딕셔너리 리스트
    """
    return await _search_youtube(query, max_results)


if __name__ == "__main__":
    transport = "stdio"
    if len(sys.argv) > 1 and sys.argv[1] == "sse":
        transport = "sse"
    MCP.run(transport=transport)
