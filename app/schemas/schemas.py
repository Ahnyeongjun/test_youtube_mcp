from pydantic import BaseModel


class SearchRequest(BaseModel):
    stakeholder: str
    tone: str
    summary: str
    core_keywords: list[str]
    keywords: list[str]
    category: str
    source_video_id: str


class SearchResponse(BaseModel):
    video_ids: list[str]
