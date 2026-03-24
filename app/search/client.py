import os
from openai import AsyncOpenAI
from dotenv import load_dotenv

from app.schemas.schemas import SearchRequest, SearchResponse
from app.utils.youtube import (
    extract_video_id,
    get_video_details,
    search_youtube,
)

load_dotenv()

_openai = AsyncOpenAI()


async def _pick_candidates(source: dict, results: list[dict]) -> list[str]:
    """snippet만 보고 반대관점 후보 video_id 최대 10개 선별."""
    candidates_text = "\n".join(
        f"[{r['video_id']}] {r['title']} / {r['description']}"
        for r in results
    )
    prompt = f"""원본 영상:
제목: {source['title']}
설명: {source['description']}

아래 검색 결과 중 원본과 반대관점이거나 비판적인 영상의 video_id를 최대 10개 골라줘.
반대관점이 없으면 관련 영상이라도 골라서 반드시 5개 이상 포함해.
video_id만 콤마로 구분해서 반환해. 다른 말 하지 마.

검색 결과:
{candidates_text}"""

    resp = await _openai.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=200,
    )
    raw = resp.choices[0].message.content.strip()
    return [vid.strip() for vid in raw.split(",") if vid.strip()]


async def _final_select(source: dict, details: list[dict]) -> list[str]:
    """전체 description 보고 최종 5개 선별."""
    details_text = "\n\n".join(
        f"[{d['video_id']}]\n제목: {d['title']}\n설명: {d['description']}"
        for d in details
    )
    prompt = f"""원본 영상:
제목: {source['title']}
설명: {source['description']}

아래 후보 영상 중 원본과 반대관점인 영상을 우선으로 5개 선택해.
반대관점이 부족하면 비슷한 관점의 관련 영상으로 채워서 반드시 5개 반환해.
video_id만 콤마로 구분해서 반환해. 다른 말 하지 마.

후보 영상:
{details_text}"""

    resp = await _openai.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=100,
    )
    raw = resp.choices[0].message.content.strip()
    return [vid.strip() for vid in raw.split(",") if vid.strip()][:5]


async def find_opposite_videos(request: SearchRequest) -> SearchResponse:
    # 1. 원본 영상 정보 조회
    source_id = extract_video_id(request.url)
    source = await get_video_details(source_id)

    # 2. 검색 쿼리 생성 + 50개 가져오기
    query = f"{source['title']} 반대 비판"
    results = await search_youtube(query, max_results=50, exclude_ids=[source_id])

    # 3. snippet 기반으로 후보 10개 추리기 (gpt-4.1-mini, 저렴)
    candidate_ids = await _pick_candidates(source, results)

    # 4. 후보 각각 전체 description 조회
    details = []
    for vid_id in candidate_ids:
        try:
            details.append(await get_video_details(vid_id))
        except Exception:
            pass

    # 5. 전체 description 보고 최종 5개 선별 (gpt-4.1-mini)
    final_ids = await _final_select(source, details)

    return SearchResponse(video_ids=final_ids)
