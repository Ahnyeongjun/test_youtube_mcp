# YouTube MCP Server - 반대관점 영상 탐색

## 목표

Java Spring(mapin-be)의 fallback 검색을 대체.
OpenAI Agent가 YouTube search tool을 반복 호출해 반대관점 영상을 탐색한다.

## 전체 구조

```
Java Spring (mapin-be) :8080
    ↓ POST /api/find-opposite
Python FastAPI (test_youtube_mcp) :8082
    ↓ MCP tool 호출 (SSE)
Python MCP Server :8071
    ↓ YouTube Data API v3 (regionCode=KR, relevanceLanguage=ko)
YouTube 검색 결과
    ↑ GPT가 쿼리 바꿔가며 반복 검색
    ↑ 반대관점 videoId 최대 5개 반환
```

## 프로젝트 구조

```
test_youtube_mcp/
├── app/
│   ├── main.py              # FastAPI 진입점 + MCP 서버 프로세스 실행
│   ├── api/
│   │   └── api.py           # POST /api/find-opposite 엔드포인트
│   ├── search/
│   │   ├── server.py        # FastMCP 서버 (search_youtube tool 등록)
│   │   └── client.py        # OpenAI Agent 로직 (반복 검색)
│   ├── schemas/
│   │   └── schemas.py       # 요청/응답 Pydantic 스키마
│   └── utils/
│       └── youtube.py       # YouTube Data API v3 래퍼
├── pyproject.toml
├── .env.example
└── PLAN.md
```

## Phase 1 — 프로젝트 기반 세팅

- [ ] 기존 MCP-main 파일 정리 (여행 관련 코드 제거)
- [ ] `pyproject.toml` 의존성 업데이트
  - `fastapi`, `uvicorn`, `openai-agents`, `python-dotenv`, `httpx`
- [ ] `.env.example` 작성
  ```
  OPENAI_API_KEY=
  YOUTUBE_API_KEY=
  ```
- [ ] 디렉토리 구조 생성

## Phase 2 — YouTube MCP Tool 구현

**`app/utils/youtube.py`**
- YouTube Data API v3 `search.list` 호출
- 파라미터: `regionCode=KR`, `relevanceLanguage=ko`, `part=snippet`
- 반환: `videoId`, `title`, `description`

**`app/search/server.py`**
```python
MCP = FastMCP(name="youtube_search_mcp_server", port=8071, host="localhost")

def search_youtube(query: str, max_results: int = 20) -> list[VideoResult]:
    """YouTube에서 영상을 검색한다. videoId, 제목, 설명을 반환한다."""
    ...

MCP.add_tool(search_youtube)
MCP.run(transport="sse")
```

## Phase 3 — Agent 로직 (반복 검색)

**`app/search/client.py`**

Agent 전략:
1. `coreKeywords` + 반대 입장 키워드 조합으로 첫 검색
2. 결과 평가 후 반대관점 부족하면 다른 쿼리로 재검색
3. 최대 5번 검색 시도
4. 반대관점 videoId 최대 5개 반환 (못 찾으면 관련 영상이라도 반환)
5. `sourceVideoId`는 결과에서 제외

```python
output_type = SearchResponse  # {"video_ids": ["vid1", ...]}

agent = Agent(
    model="gpt-4.1",
    model_settings=ModelSettings(tool_choice="required"),
    instructions=INSTRUCTION,
    mcp_servers=[mcp_server],
    output_type=SearchResponse
)
```

## Phase 4 — REST API 엔드포인트

**`app/api/api.py`**

```
POST /api/find-opposite

Request:
{
  "stakeholder": "정부",
  "tone": "옹호",
  "summary": "금리 인상 정책 지지 내용",
  "core_keywords": ["금리", "한국은행"],
  "keywords": ["금리", "통화정책", "기준금리"],
  "category": "economy",
  "source_video_id": "abc123"
}

Response:
{
  "video_ids": ["vid1", "vid2", "vid3"]
}
```

## Phase 5 — Java 연동 (mapin-be)

**새 클래스**: `McpFallbackClient`
- `POST http://localhost:8082/api/find-opposite` 호출
- `List<String>` videoIds 반환

**`RecommendationService.tryFallbackSearch` 수정**
- 기존: `youtubeSearchClient` → 50개 → `fallbackScreener` → 5개
- 변경: `mcpFallbackClient.findOppositeVideos(content)` → videoIds

## 진행 상태

- [ ] Phase 1 — 프로젝트 기반 세팅
- [ ] Phase 2 — YouTube MCP Tool 구현
- [ ] Phase 3 — Agent 로직
- [ ] Phase 4 — REST API 엔드포인트
- [ ] Phase 5 — Java 연동
