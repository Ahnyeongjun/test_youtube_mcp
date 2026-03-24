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
from app.utils.youtube import (
    search_youtube as _search_youtube,
    get_video_details as _get_video_details,
    extract_video_id,
)

load_dotenv()

MCP = FastMCP(name="youtube_search_mcp_server", host="localhost", port=8071)


@MCP.tool()
async def get_video_details(url: str) -> dict:
    """YouTube URL 또는 video ID로 영상 제목과 설명을 조회한다.

    Args:
        url: YouTube URL (https://youtube.com/watch?v=..., youtu.be/...) 또는 video ID

    Returns:
        video_id, title, description을 담은 딕셔너리
    """
    video_id = extract_video_id(url)
    return await _get_video_details(video_id)


@MCP.tool()
async def search_youtube(
    query: str,
    max_results: int = 50,
    exclude_ids: list[str] | None = None,
) -> list[dict]:
    """YouTube에서 영상을 검색한다.

    Args:
        query: 검색 쿼리 (한국어 권장)
        max_results: 최대 결과 수 (기본값 50, 최대 50)
        exclude_ids: 결과에서 제외할 video_id 목록 (이전 검색 결과 + 원본 영상 ID)

    Returns:
        video_id, title, description을 담은 딕셔너리 리스트
    """
    return await _search_youtube(query, max_results, exclude_ids)


if __name__ == "__main__":
    transport = "stdio"
    if len(sys.argv) > 1 and sys.argv[1] == "sse":
        transport = "sse"
    MCP.run(transport=transport)
