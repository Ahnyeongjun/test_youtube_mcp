import os
import re
import httpx
from typing import TypedDict


class VideoResult(TypedDict):
    video_id: str
    title: str
    description: str


def extract_video_id(url: str) -> str:
    """YouTube URL에서 video ID를 추출한다."""
    patterns = [
        r"(?:v=|youtu\.be/|shorts/)([A-Za-z0-9_-]{11})",
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    # URL이 아니라 video ID 자체일 수도 있음
    if re.match(r"^[A-Za-z0-9_-]{11}$", url):
        return url
    raise ValueError(f"YouTube video ID를 추출할 수 없습니다: {url}")


async def get_video_details(video_id: str) -> VideoResult:
    """YouTube video ID로 영상 제목과 설명을 조회한다."""
    api_key = os.environ["YOUTUBE_API_KEY"]
    params = {
        "key": api_key,
        "id": video_id,
        "part": "snippet",
    }
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            "https://www.googleapis.com/youtube/v3/videos", params=params
        )
        resp.raise_for_status()
        data = resp.json()

    items = data.get("items", [])
    if not items:
        raise ValueError(f"영상을 찾을 수 없습니다: {video_id}")

    snippet = items[0]["snippet"]
    return VideoResult(
        video_id=video_id,
        title=snippet["title"],
        description=snippet.get("description", "")[:500],  # 500자 제한
    )


async def search_youtube(
    query: str,
    max_results: int = 50,
    exclude_ids: list[str] | None = None,
) -> list[VideoResult]:
    api_key = os.environ["YOUTUBE_API_KEY"]
    params = {
        "key": api_key,
        "q": query,
        "part": "snippet",
        "type": "video",
        "maxResults": max_results,
        "regionCode": "KR",
        "relevanceLanguage": "ko",
    }
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            "https://www.googleapis.com/youtube/v3/search", params=params
        )
        resp.raise_for_status()
        data = resp.json()

    excluded = set(exclude_ids or [])
    return [
        VideoResult(
            video_id=item["id"]["videoId"],
            title=item["snippet"]["title"],
            description=item["snippet"]["description"],
        )
        for item in data.get("items", [])
        if item["id"]["videoId"] not in excluded
    ]
