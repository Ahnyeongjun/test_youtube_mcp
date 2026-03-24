import os
from openai import AsyncOpenAI
from dotenv import load_dotenv

from app.schemas.schemas import SearchRequest, SearchResponse
from app.utils.youtube import extract_video_id, get_video_details, search_youtube

load_dotenv()

_openai = AsyncOpenAI()


async def find_opposite_videos(request: SearchRequest) -> SearchResponse:
    # 1. 원본 영상 정보 조회
    source_id = extract_video_id(request.url)
    source = await get_video_details(source_id)

    # 2. 50개 검색 (원본 제외)
    query = f"{source['title']} 반대 비판"
    results = await search_youtube(query, max_results=50, exclude_ids=[source_id])

    # 3. LLM 1회: snippet 보고 반대관점 5개 바로 선별
    candidates_text = "\n".join(
        f"[{r['video_id']}] {r['title']} / {r['description']}"
        for r in results
    )
    prompt = f"""원본 영상:
제목: {source['title']}
설명: {source['description']}

아래 검색 결과 중 원본과 반대관점이거나 비판적인 영상의 video_id를 5개 골라줘.
반대관점이 부족하면 관련 영상으로 채워서 반드시 5개 반환해.
video_id만 콤마로 구분해서 반환해. 다른 말 하지 마.

검색 결과:
{candidates_text}"""

    resp = await _openai.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=100,
    )
    raw = resp.choices[0].message.content.strip()
    video_ids = [vid.strip() for vid in raw.split(",") if vid.strip()][:5]

    return SearchResponse(video_ids=video_ids)
