"""
YouTube 검색 MCP 서버

실행 방법:
  # 1. stdio 모드 (Claude Desktop - raw 툴만, OPENAI_API_KEY 불필요)
  python -m app.search.server

  # 2. SSE 모드 (FastAPI 연동 - find_opposite_videos 포함, OPENAI_API_KEY 필요)
  python -m app.search.server sse

  # 3. MCP Inspector로 테스트
  mcp dev app/search/server.py
"""
import sys
import json
import asyncio
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from app.utils.youtube import (
    search_youtube as _search_youtube,
    get_video_details as _get_video_details,
    extract_video_id,
)

load_dotenv()

_transport = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] == "sse" else "stdio"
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


# SSE 모드일 때만 등록: OpenAI 스코어링 포함
if _transport == "sse":
    from openai import AsyncOpenAI
    from app.schemas.schemas import VideoAnalysis

    _openai = AsyncOpenAI()
    _semaphore: asyncio.Semaphore | None = None

    def _get_semaphore() -> asyncio.Semaphore:
        global _semaphore
        if _semaphore is None:
            _semaphore = asyncio.Semaphore(10)
        return _semaphore

    _EXTRACT_SYSTEM = """너는 YouTube 영상 메타데이터 분석기야.
영상 제목과 설명을 받으면 아래 JSON 형식으로만 응답해.
{
  "keywords": ["키워드1", "키워드2", ...],
  "stance_score": 0.0,
  "stance_reason": "입장 근거 한 줄"
}
다른 말 하지 마. JSON만."""

    async def _extract_analysis(video_id: str, title: str, description: str) -> VideoAnalysis:
        async with _get_semaphore():
            resp = await _openai.chat.completions.create(
                model="gpt-4.1-mini",
                messages=[
                    {"role": "system", "content": _EXTRACT_SYSTEM},
                    {"role": "user", "content": f"제목: {title}\n설명: {description}"},
                ],
                max_tokens=200,
                response_format={"type": "json_object"},
            )
        data = json.loads(resp.choices[0].message.content)
        return VideoAnalysis(video_id=video_id, **data)

    def _opposition_score(source: VideoAnalysis, candidate: VideoAnalysis) -> float:
        overlap = len(set(source.keywords) & set(candidate.keywords)) / max(len(source.keywords), 1)
        stance_diff = abs(source.stance_score - candidate.stance_score) / 2.0
        return round(overlap * stance_diff, 3)

    @MCP.tool()
    async def find_opposite_videos(url: str) -> list[dict]:
        """YouTube URL을 받아 반대관점 영상을 opposition_score와 함께 반환한다.

        Args:
            url: YouTube URL 또는 video ID

        Returns:
            video_id, title, opposition_score를 담은 딕셔너리 리스트 (상위 5개)
        """
        source_id = extract_video_id(url)
        source_detail = await _get_video_details(source_id)
        source_analysis = await _extract_analysis(
            source_id, source_detail["title"], source_detail["description"]
        )

        results = await _search_youtube(
            f"{source_detail['title']} 반대 비판",
            max_results=50,
            exclude_ids=[source_id],
        )

        analyses = await asyncio.gather(*[
            _extract_analysis(r["video_id"], r["title"], r["description"])
            for r in results
        ], return_exceptions=True)

        scored = sorted(
            [
                {
                    "video_id": a.video_id,
                    "title": next(r["title"] for r in results if r["video_id"] == a.video_id),
                    "opposition_score": _opposition_score(source_analysis, a),
                }
                for a in analyses
                if isinstance(a, VideoAnalysis)
            ],
            key=lambda x: x["opposition_score"],
            reverse=True,
        )
        return scored[:5]


if __name__ == "__main__":
    MCP.run(transport=_transport)
