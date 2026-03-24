from pydantic import BaseModel, field_validator
from typing import Annotated
from annotated_types import MinLen


class SearchRequest(BaseModel):
    url: str  # YouTube URL 또는 video ID


class SearchResponse(BaseModel):
    video_ids: Annotated[list[str], MinLen(5)]

    @field_validator("video_ids", mode="before")
    @classmethod
    def deduplicate(cls, v: list[str]) -> list[str]:
        seen = set()
        return [x for x in v if not (x in seen or seen.add(x))]


class VideoAnalysis(BaseModel):
    """LLM이 영상 1개에서 추출하는 구조화된 메타데이터."""
    video_id: str
    keywords: list[str]       # 핵심 키워드 (예: ["금리", "한국은행", "통화정책"])
    stance_score: float       # 주제에 대한 입장: -1.0(강한 반대) ~ 1.0(강한 찬성)
    stance_reason: str        # 점수 근거 한 줄 요약
    search_queries: list[str] # 반대관점 검색용 쿼리 목록 (다양한 조합 3~5개)
