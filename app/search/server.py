"""
YouTube 검색 MCP 서버

실행 방법:
  # 1. stdio 모드 (Claude Desktop / MCP Inspector) - OPENAI_API_KEY 불필요
  python -m app.search.server

  # 2. SSE 모드 (FastAPI 연동, :8071)
  python -m app.search.server sse

  # 3. MCP Inspector로 테스트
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
        url: YouTube URL 또는 video ID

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
        query: 검색 쿼리
        max_results: 최대 결과 수 (기본값 50, 최대 50)
        exclude_ids: 결과에서 제외할 video_id 목록
    """
    return await _search_youtube(query, max_results, exclude_ids)


@MCP.tool()
async def find_opposite_videos(url: str) -> list[dict]:
    """YouTube URL을 받아 반대관점 후보 영상 목록을 반환한다.
    반대관점 판단 및 스코어링은 호출한 AI가 수행한다.

    Args:
        url: YouTube URL 또는 video ID

    Returns:
        원본 영상 정보 + 검색된 후보 영상 50개 (video_id, title, description)
    """
    import traceback
    try:
        print(f"[find_opposite_videos] url={url}", file=sys.stderr)
        source_id = extract_video_id(url)
        print(f"[find_opposite_videos] source_id={source_id}", file=sys.stderr)
        source = await _get_video_details(source_id)
        print(f"[find_opposite_videos] source fetched: {source['title']}", file=sys.stderr)
        candidates = await _search_youtube(
            f"{source['title']} 반대 비판",
            max_results=50,
            exclude_ids=[source_id],
        )
        print(f"[find_opposite_videos] candidates={len(candidates)}", file=sys.stderr)
        return {"source": source, "candidates": candidates}
    except Exception as e:
        print(f"[find_opposite_videos] ERROR: {e}\n{traceback.format_exc()}", file=sys.stderr)
        raise


if __name__ == "__main__":
    transport = "stdio"
    if len(sys.argv) > 1 and sys.argv[1] == "sse":
        transport = "sse"
    MCP.run(transport=transport)
