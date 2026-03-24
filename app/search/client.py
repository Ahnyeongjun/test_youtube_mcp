import json
import os
from openai import AsyncOpenAI
from dotenv import load_dotenv

from app.schemas.schemas import SearchRequest, SearchResponse, VideoAnalysis
from app.utils.youtube import extract_video_id, get_video_details, search_youtube

load_dotenv()

_openai = AsyncOpenAI()

_EXTRACT_SYSTEM = """너는 YouTube 영상 메타데이터 분석기야.
영상 제목과 설명을 받으면 아래 JSON 형식으로만 응답해.
{
  "keywords": ["키워드1", "키워드2", ...],  // 핵심 주제 키워드 3~7개
  "stance_score": 0.0,  // 주제에 대한 입장: -1.0(강한 반대/비판) ~ 0(중립) ~ 1.0(강한 찬성/옹호)
  "stance_reason": "입장 근거 한 줄"
}
다른 말 하지 마. JSON만."""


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


def _opposition_score(source: VideoAnalysis, candidate: VideoAnalysis) -> float:
    """같은 주제인지(keyword overlap) × 반대 관점인지(stance 차이)."""
    overlap = len(set(source.keywords) & set(candidate.keywords)) / max(len(source.keywords), 1)
    stance_diff = abs(source.stance_score - candidate.stance_score) / 2.0  # 0~1 정규화
    return overlap * stance_diff


async def find_opposite_videos(request: SearchRequest) -> SearchResponse:
    # 1. 원본 영상 정보 + 분석
    source_id = extract_video_id(request.url)
    source_detail = await get_video_details(source_id)
    source_analysis = await _extract_analysis(
        source_id, source_detail["title"], source_detail["description"]
    )

    # 2. 검색 결과 50개 (원본 제외)
    query = f"{source_detail['title']} 반대 비판"
    results = await search_youtube(query, max_results=50, exclude_ids=[source_id])

    # 3. 후보 전체 분석 (배치: 1 LLM 호출/영상 → gpt-4.1-mini라 저렴)
    import asyncio
    analyses = await asyncio.gather(*[
        _extract_analysis(r["video_id"], r["title"], r["description"])
        for r in results
    ], return_exceptions=True)

    # 4. opposition_score 계산 후 상위 5개 정렬 (LLM 판단 없음, 순수 수치)
    scored = [
        (a, _opposition_score(source_analysis, a))
        for a in analyses
        if isinstance(a, VideoAnalysis)
    ]
    scored.sort(key=lambda x: x[1], reverse=True)

    video_ids = [a.video_id for a, _ in scored[:5]]
    return SearchResponse(video_ids=video_ids)
