from pydantic import BaseModel
from typing import Annotated
from annotated_types import MinLen


class SearchRequest(BaseModel):
    url: str  # YouTube URL 또는 video ID


class OppositeVideo(BaseModel):
    video_id: str
    title: str
    opposition_score: float


class SearchResponse(BaseModel):
    results: Annotated[list[OppositeVideo], MinLen(1)]


class VideoAnalysis(BaseModel):
    """LLM이 영상 1개에서 추출하는 구조화된 메타데이터."""
    video_id: str
    keywords: list[str]           # 핵심 키워드 (예: ["금리", "한국은행", "통화정책"])
    stance_score: float           # 주제에 대한 입장: -1.0(강한 반대) ~ 1.0(강한 찬성)
    stance_reason: str            # 점수 근거 한 줄 요약
    opposition_queries: list[str] # 반대/비판 관점 탐색용 쿼리 2개
    keyword_query: str            # 폴백: 키워드 기반 광범위 탐색 쿼리
