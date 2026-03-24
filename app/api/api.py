from fastapi import APIRouter
from app.schemas.schemas import SearchRequest, SearchResponse
from app.search.client import find_opposite_videos

router = APIRouter(prefix="/api")


@router.post("/find-opposite", response_model=SearchResponse)
async def find_opposite(request: SearchRequest) -> SearchResponse:
    """원본 영상의 반대관점 YouTube 영상 ID를 최대 5개 반환합니다."""
    return await find_opposite_videos(request)
