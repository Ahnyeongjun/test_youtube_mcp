import os
import httpx
from typing import TypedDict


class VideoResult(TypedDict):
    video_id: str
    title: str
    description: str


async def search_youtube(query: str, max_results: int = 20) -> list[VideoResult]:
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

    return [
        VideoResult(
            video_id=item["id"]["videoId"],
            title=item["snippet"]["title"],
            description=item["snippet"]["description"],
        )
        for item in data.get("items", [])
    ]
