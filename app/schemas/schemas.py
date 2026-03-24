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
