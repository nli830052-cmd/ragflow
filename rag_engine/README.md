# 자체 RAG 엔진 (Jev 없는 버전)

Dify 없이 동작하는 검색·답변 엔진입니다. 모든 서비스는 이 PC 안(127.0.0.1)에서만 돌고, 설치가 끝나면 인터넷이 필요 없습니다.

| 구성 | 도구 | 주소 |
|---|---|---|
| 벡터DB | Qdrant 1.20.2 (Windows 실행 파일, 통계 전송 끔) | 127.0.0.1:6333 |
| 의미 검색 | TEI + bge-m3 | 127.0.0.1:6381 |
| 키워드 검색 | Kiwi 형태소 → BM25 (Qdrant 희소 벡터, IDF) | Qdrant 안 |
| 리랭커 | TEI + bge-reranker-v2-m3 | 127.0.0.1:6382 |
| LLM | Ollama gemma3n:e4b | 127.0.0.1:11434 |
| 엔진 API | FastAPI (`/health`, `/search`, `/ask`) | 127.0.0.1:8100 |

## 실행 순서
```powershell
# 1) Qdrant
C:\lyn\dify-lab\bin\qdrant\start_qdrant.ps1
# 2) (최초 1회) 청크 색인
.venv-eval\Scripts\python -X utf8 scripts\offline_guard.py rag_engine\engine.py index data\hansu\engine\chunks_R1.jsonl
# 3) API
.venv-eval\Scripts\python -X utf8 scripts\offline_guard.py rag_engine\api.py
```
`offline_guard.py`는 127.0.0.1 밖으로 나가는 연결을 모두 막습니다. 엔진은 이 상태에서 시험했습니다.

## 파일
- `config.yaml`: 주소·모델·검색 후보 수. 나중에 서버로 옮길 때 이 파일의 주소만 바꿉니다.
- `engine.py`: 색인, 검색(의미 + 키워드 → 리랭커), 답변(프롬프트 v6 + 답변 보정)
- `api.py`: HTTP API
- `prompt_v6.txt`: Dify 시험과 같은 프롬프트
- 청크 세트: `data/hansu/engine/chunks_H5.jsonl` (Dify H5 그대로), `chunks_R1.jsonl` (표·용어 검수 반영)
- 청크 만들기: `scripts/engine_chunk.py` (Dify '일반' 규칙과 같은 방식, 빈 줄 단위 + 1024자)
- 128문항 시험: `scripts/engine_qa_run.py --tag 이름 [--collection hansu_R1] [--retrieval-only]`

## 화면 (Day 2 ⑤)
`http://127.0.0.1:8100/` — 대화 · 관리자(검색 1~20위) · 피드백 기록. 원본 쪽 이미지는 `ui.page_img`, 그림은 `ui.figures`, 피드백은 `ui.feedback`(jsonl)에 저장. 추가 API: `POST/GET /feedback`, `/page_img/pNNN.jpg`, `/figs/pNNN_N.png`.

## 근거 형광펜
`evidence.py` — `/ask` 결과의 `evidence`: 답이 인용한 쪽에서 근거 줄의 좌표(PDF pt). 좌표는 `data/hansu/engine/ocr_lines.json`(OCR 캐시에서 추출). 정확도 확인: `scripts/evidence_eval.py`.
