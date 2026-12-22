# Dify RAG Lab (로컬, 외부 전송 없음)

## 구성
- Dify 1.19.0: `C:\lyn\dify\docker` (compose 프로젝트명 `dify`, http://localhost:8080)
- 임베딩: 기존 `tei-bge-m3` 컨테이너 (BAAI/bge-m3, 1024차원, 최대 4096토큰, CPU) -> Dify 플러그인 `langgenius/huggingface_tei:0.1.12`, 주소 `http://host.docker.internal:6380`
- 벡터 저장소: Dify 기본 Weaviate (별도 Vector DB 미추가)
- 스크립트: `scripts/dify_session.ps1` (콘솔 API 로그인 헬퍼. `DIFY_EMAIL`, `DIFY_PASSWORD` 환경변수 필요)

## 기동/중지
```
cd C:\lyn\dify\docker
docker compose up -d      # 기동
docker compose stop       # 중지 (데이터 보존)
```
RAGFlow 스택(프로젝트명 `docker`)은 포트 80/443을 쓰므로 Dify와 분리했다. 메모리 때문에 현재 중지 상태.

## 업로드 제한 상향 / GPU 임베딩 (실측)
- `C:\lyn\dify\docker\.env`: `UPLOAD_FILE_SIZE_LIMIT=200`, `KNOWLEDGE_UPLOAD_FILE_SIZE_LIMIT_FOR_PAID_PLAN=200`, `UPLOAD_FILE_BATCH_LIMIT=20`, `NGINX_CLIENT_MAX_BODY_SIZE=300M` (기본 15MB/5개/100M)
- GPU TEI: 컨테이너 `tei-bge-m3-gpu` (`ghcr.io/huggingface/text-embeddings-inference:89-1.8`, RTX 4060), 포트 6381, 모델 볼륨 `tei-models` 공유. Dify 임베딩 주소는 `http://host.docker.internal:6381`.
  기존 CPU 컨테이너 `tei-bge-m3`(6380)는 그대로 유지.
- 속도 비교(16개 텍스트 x 약 900자): CPU 32,925ms / GPU 366ms (약 90배)
- 원본 30.9MB 전체(`하천 유지·보수 매뉴얼(2026).pdf`): 1597청크, 파싱 약 80초 + 분할/인덱싱 약 30초 = 총 111초 (발췌본 368청크는 CPU로 343초)
- 주의: GPU(fp16 가능성)와 CPU(fp32) 임베딩은 값이 미세하게 달라 CPU로 만든 발췌본 지식베이스와 직접 비교하면 안 된다. 방법론 비교는 같은 임베딩 서버로 통일할 것.
- 원본 전체 지식베이스 id: `4bd34995-23db-415f-8cf9-26701d4277cb` (발췌본: `5f8116cc-5644-4195-b868-aaf63cf8114f`)

## 실험 결과·방법론 비교
`EXPERIMENTS.md` 참고 (파서 / 청킹 / 검색 / 그림 처리 비교, 한계, 미구현 목록).

## 디렉터리
- `eval/golden.json` 일반 질문 28개, `eval/golden_figure.json` 그림 전용 질문 7개
- `eval/results/` 실험별 요약(JSON)과 질문별 상세(CSV), `_comparison.csv` 누적 비교표
- `eval/kb/_index.jsonl` 지식베이스 id와 구축 시간
- `scripts/` run_eval.py(평가), build_kb.py(지식베이스 생성), convert_docling.py(Docling 변환), compare.py(비교표)
- `data/` 원본 사본, 페이지별 텍스트, Docling 변환 결과
