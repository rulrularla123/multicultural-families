# 배포 준비 점검 (2026-12-02)

- 작성: 김태후 (Claude Code 보조)
- 목적: README의 "배포 주소"를 채우기 전에, 지금 저장소로 배포할 수 있는지와 배포 전에 정할 것·고칠 것을 정리한다. **아직 배포하지 않았다.**
- 상태: 팀 결정 전 초안. 아래 "정할 것"이 정해지면 이 문서를 배포 결정 기록으로 바꾼다.

## 1. 지금 상태

- `main`에는 배포 설정이 없다. 화면의 서버 주소가 `http://127.0.0.1:8000/api/v1`로 고정돼 있다(`frontend/src/api/client.ts`).
- 김민건 브랜치 `fix/large-scale-fixes`(`b6b3c2f`, PR 전)에 배포에 쓸 구성이 있다.
  - 루트 `docker-compose.yml`: `db`(pgvector) + `backend` + `frontend`(nginx)
  - `frontend/Dockerfile`·`nginx.conf`: 화면을 빌드해 nginx로 내보내고 `/api/`·`/health`를 서버로 넘긴다(SSE 버퍼링 끔)
  - `VITE_API_BASE_URL` 환경변수, 요청 제한(`rate_limit_*_per_min`), `/usage/summary` 관리자 키(`ADMIN_API_KEY`)

## 2. 실행해서 확인한 것

`fix/large-scale-fixes`(`b6b3c2f`)를 별도 작업 폴더에 받아 `LLM_FAKE=true docker compose -p moabom-deploycheck up -d --build --wait`로 띄웠다. 확인 뒤 `down -v`로 지웠다.

| 확인 | 결과 |
| --- | --- |
| 컨테이너 3개 | `db`·`backend`·`frontend` 모두 healthy |
| 화면 `http://127.0.0.1:8080/` | 200 |
| nginx 경유 `/health` | `status: ok`, 문서 11·조문 4,396·청크 768·임베딩 0, `llm_fake: true` |
| nginx 경유 스트리밍 `/api/v1/chat/stream` | `stage`→`delta`→`stage`→`answer` 순서로 끝까지 옴 |
| nginx 경유 API 흐름 (`check_api_flow.py --base http://127.0.0.1:8080`, #169) | 45 passed, 1 failed. 실패 1건은 서류 API 분당 10회 제한에 걸린 429이고, 같은 요청을 따로 보내면 415로 정상 |

확인하지 않은 것: 실제 OpenAI·Azure 키로 실행, 화면을 브라우저로 끝까지 조작, 클라우드 서버에서 실행.

## 3. 공개 배포 전에 고칠 것

| # | 문제 | 근거 | 고치는 방향 |
| --- | --- | --- | --- |
| 1 | 실제 AI 키가 컨테이너에 전달되지 않는다 | `docker-compose.yml`의 `backend.environment`에 `DATABASE_URL`·`LLM_FAKE`·`CORS_ORIGINS`만 있음. `OPENAI_API_KEY`·`AZURE_TRANSLATOR_KEY`·`AZURE_TRANSLATOR_REGION`·`ADMIN_API_KEY` 없음 | `env_file: ./backend/.env` 또는 항목 추가. 키는 서버에만 둔다 |
| 2 | 요청 제한을 익명 ID만 바꾸면 피할 수 있다 | `backend/app/core/rate_limit.py`가 `X-Client-Id`가 있으면 그 값으로 센다. 익명 ID는 브라우저가 만드는 값이다. ID가 없으면 `request.client.host`를 쓰는데 nginx 뒤에서는 nginx 주소다 | 공개 배포에서는 실제 사용자 IP(`X-Forwarded-For`) 기준 제한이나 하루 전체 호출 상한을 둔다. OpenAI 비용 상한과 함께 정한다 |
| 3 | DB 비밀번호가 `legal`로 고정이다 | `docker-compose.yml`의 `POSTGRES_PASSWORD`, `DATABASE_URL` | 환경변수로 받는다. DB 포트는 밖으로 열지 않는다(지금도 열지 않음) |
| 4 | 서버 8000 포트를 밖으로 연다 | `backend.ports: "8000:8000"` | nginx가 안에서 넘겨주므로 공개 서버에서는 뺀다 |
| 5 | HTTPS가 없다 | nginx가 80만 듣는다. 클라이언트 미팅 2에서 "전송 구간 암호화 확인" 요청 | 배포 플랫폼의 TLS나 앞단 프록시로 HTTPS 주소만 공개 |
| 6 | 실제 AI 시연 준비 | `LLM_FAKE` 기본값이 `true`. 배포 DB에 요약·임베딩이 없음(임베딩 0) | `LLM_FAKE=false`로 두고 배포 DB에서 `ingest summarize`·`embed`를 한 번 실행(비용 발생) |
| 7 | `/questions` 익명 격리 | main에서는 `X-Client-Id`를 확인하지 않음(API.md 4절) | `fix/large-scale-fixes`의 마이그레이션 `0003`이 고침. 그 브랜치가 병합돼야 함 |

## 4. 팀이 정할 것

| 항목 | 선택지 | 비고 |
| --- | --- | --- |
| 배포 코드 | `fix/large-scale-fixes`를 나눠 PR·리뷰 후 병합 / 배포 설정만 따로 PR | 기능 동결 기준(RUNBOOK 1절 `78e8f27`)을 PM이 다시 정해야 함 |
| 어디에 올릴지 | 서버 1대에 `docker compose` / 화면·서버·DB를 각각 관리형 서비스에 | DB는 pgvector가 되는 PostgreSQL 16이어야 함 |
| 주소·HTTPS | 플랫폼 기본 주소 / 별도 도메인 | 3절 5번 |
| 키·비용 | 누가 OpenAI·Azure 키와 결제를 맡는지, 하루 상한 | PRD "미정" 표의 비용 상한·결제 담당 |
| 공개 범위·기간 | 데모 기간만 열기 / 계속 열기 | 로그인 없는 공개 주소라 누구나 호출 가능 |

## 5. 정해지면 할 순서

1. 배포 코드를 main에 병합하고 3절 1~5번을 고친 PR을 리뷰 후 병합한다.
2. 배포 서버에 `backend/.env`(키·DB 비밀번호)를 둔다. 저장소에는 올리지 않는다.
3. `docker compose up -d --build`로 띄우고, 배포 DB에서 요약·임베딩을 만든다(`LLM_FAKE=false`).
4. RUNBOOK 7절 "데모 전 점검"을 배포 주소로 돌리고, `check_api_flow.py --base <배포 주소>`로 흐름을 확인한다(요청 제한 때문에 시간을 두고).
5. README "배포 주소"에 주소를 적고, 스크린샷을 실제 모델 화면으로 다시 찍는다.
