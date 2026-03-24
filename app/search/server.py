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
import json
import asyncio
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from openai import AsyncOpenAI
from app.utils.youtube import (
    search_youtube as _search_youtube,
    get_video_details as _get_video_details,
    extract_video_id,
)
from app.schemas.schemas import VideoAnalysis

load_dotenv()

MCP = FastMCP(name="youtube_search_mcp_server", host="localhost", port=8071)
_openai = AsyncOpenAI()

_EXTRACT_SYSTEM = """너는 YouTube 영상 메타데이터 분석기야.
영상 제목과 설명을 받으면 아래 JSON 형식으로만 응답해.
{
  "keywords": ["키워드1", "키워드2", ...],
  "stance_score": 0.0,
  "stance_reason": "입장 근거 한 줄",
  "opposition_queries": ["반대관점 쿼리1", "반대관점 쿼리2"],
  "keyword_query": "핵심 키워드만 나열한 중립 쿼리"
}
opposition_queries: 반대/비판 관점 영상 탐색용 쿼리 정확히 2개. 핵심어 2~3개, 특수문자 없이.
keyword_query: 주제 키워드 기반 광범위 탐색용 쿼리 1개. 비슷한 주제라도 찾기 위해 중립적으로.
다른 말 하지 마. JSON만."""

_SCORE_SYSTEM = """너는 YouTube 영상 관점 분석기야.
source 영상 정보와 후보 영상 목록을 받으면, 반대관점 점수 기준으로 정렬해 반드시 5개를 아래 JSON 형식으로만 응답해.
후보가 5개 미만이면 있는 것 전부 반환해.
{"results": [{"video_id": "...", "opposition_score": 0.85}, ...]}
opposition_score: 0.0(무관/동일관점) ~ 1.0(완전 반대관점). 다른 말 하지 마. JSON만."""


async def _extract_analysis(video_id: str, title: str, description: str) -> VideoAnalysis:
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


async def _score_candidates(source: VideoAnalysis, candidates: list[dict]) -> list[dict]:
    source_text = f"키워드: {source.keywords}\n입장 점수: {source.stance_score} ({source.stance_reason})"
    candidate_text = "\n".join(
        f"{i+1}. video_id={c['video_id']} 제목={c['title']} 설명={c.get('description', '')[:100]}"
        for i, c in enumerate(candidates)
    )
    resp = await _openai.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[
            {"role": "system", "content": _SCORE_SYSTEM},
            {"role": "user", "content": f"[source]\n{source_text}\n\n[후보]\n{candidate_text}"},
        ],
        max_tokens=300,
        response_format={"type": "json_object"},
    )
    data = json.loads(resp.choices[0].message.content)
    results = data.get("results", [])
    id_to_info = {c["video_id"]: c for c in candidates}
    print(f"[DEBUG] candidates: {len(candidates)}개", file=sys.stderr)
    print(f"[DEBUG] llm returned: {len(results)}개 → {[r['video_id'] for r in results]}", file=sys.stderr)
    filtered = [
        {
            "video_id": r["video_id"],
            "title": id_to_info[r["video_id"]]["title"],
            "opposition_score": r["opposition_score"],
        }
        for r in results
        if r["video_id"] in id_to_info
    ][:5]
    print(f"[DEBUG] after filter: {len(filtered)}개", file=sys.stderr)
    return filtered


@MCP.tool()
async def get_video_details(url: str) -> dict:
    """YouTube URL 또는 video ID로 영상 제목과 설명을 조회한다."""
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
    """YouTube URL을 받아 반대관점 영상을 opposition_score와 함께 반환한다.

    Args:
        url: YouTube URL 또는 video ID

    Returns:
        video_id, title, opposition_score를 담은 딕셔너리 리스트 (상위 5개, 점수 내림차순)
    """
    source_id = extract_video_id(url)
    source_detail = await _get_video_details(source_id)
    source_analysis = await _extract_analysis(
        source_id, source_detail["title"], source_detail["description"]
    )

    collected: dict[str, dict] = {}

    async def _run_query(query: str, max_results: int) -> None:
        exclude = [source_id, *collected.keys()]
        results = await _search_youtube(query, max_results=max_results, exclude_ids=exclude)
        for r in results:
            if r["video_id"] not in collected:
                collected[r["video_id"]] = {"video_id": r["video_id"], "title": r["title"], "description": r["description"]}

    # Step 1: query1 + query2 병렬 수집
    await asyncio.gather(
        _run_query(source_analysis.opposition_queries[0], 10),
        _run_query(source_analysis.opposition_queries[1], 10),
    )

    # Step 2: 부족하면 keyword_query로 넉넉하게 추가
    if len(collected) < 5:
        await _run_query(source_analysis.keyword_query, 20)

    # Step 3: 일괄 스코어링 (LLM 1회)
    return await _score_candidates(source_analysis, list(collected.values()))


if __name__ == "__main__":
    transport = "stdio"
    if len(sys.argv) > 1 and sys.argv[1] == "sse":
        transport = "sse"
    MCP.run(transport=transport)
