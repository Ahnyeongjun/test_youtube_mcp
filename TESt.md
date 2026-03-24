# 반대관점 영상 탐색 로직 분석

---

## [파이프라인 일괄]

server.py에서 YouTube API + LLM 직접 호출. 후보를 다 모은 뒤 마지막에 LLM 1회 일괄 처리.

```
1. URL → source_id 추출
2. YouTube API로 source 영상 제목/설명 조회
3. LLM → source 분석 (1회)
   - keywords, stance_score, stance_reason
   - opposition_queries 2개, keyword_query 1개

4. query1 + query2 병렬 검색 → 후보 제목 목록 수집
   - 5개 이상이면 → LLM 일괄 "상위 5개 선별 + 스코어" (1회) → 반환
   - 5개 미만이면 → keyword_query에서 부족한 갯수만큼 추가 수집
                 → LLM 일괄 "상위 5개 선별 + 스코어" (1회) → 반환
```

**LLM 호출 수**: source 분석 1 + 일괄 스코어링 1 = **항상 2회**

---

## [각 MCP 호출]

client.py agent가 `get_video_details`, `search_youtube` 등 MCP 툴을 하나씩 호출하며 단계적으로 처리.

```
1. URL → source_id 추출
2. get_video_details 툴 호출 → source 영상 제목/설명
3. LLM → source 분석 (1회)
   - opposition_queries 2개, keyword_query 1개

4. search_youtube 툴 호출 (query1 + query2)
   - 5개 이상이면 → LLM 일괄 "상위 5개 선별 + 스코어" (1회) → 반환
   - 5개 미만이면 → search_youtube 툴 호출 (keyword_query, 부족분만큼)
                 → LLM 일괄 "상위 5개 선별 + 스코어" (1회) → 반환
```

**LLM 호출 수**: source 분석 1 + 일괄 스코어링 1 = **항상 2회**

---

## 공통 핵심

- 후보 수집(YouTube API)과 스코어링(LLM)을 분리
- 수집은 YouTube API만, 스코어링은 마지막에 LLM 1회
- 두 방식 모두 항상 LLM 2회로 고정
