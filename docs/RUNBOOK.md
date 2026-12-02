# 모아봄 실행 가이드

2026-12-01 기능 동결 검증 기준은 원격 `main`의 `78e8f27a778e78105657238cf7d48412ca55e1e5`이다. 아래 절차는 새 폴더에서 코드·의존성·DB를 준비해 데모 흐름을 확인하는 절차다.

## 1. 준비

- Git, Python 3.12와 uv, Node.js 22.21.0, npm, Docker Compose v2, Chrome을 준비한다. Docker 엔진을 먼저 실행한다.
- 백엔드 8000, 프론트엔드 5173, PostgreSQL 5433 포트를 사용한다. 세 포트가 비어 있는지 확인한다. 기존 프로젝트의 DB와 충돌하면 기존 작업을 확인하고 빈 환경을 사용한다.
- 검증은 `LLM_FAKE=true`로 실행한다. `[DEV FAKE RESPONSE]`가 붙는 대역 응답으로, OpenAI·Azure 키 없이 실행할 수 있다. `LAW_SYNC_INTERVAL_HOURS=0`은 외부 법령 자동 동기화를 끈다.
- 서류 분석에는 저장소의 [가상 안내문](../backend/data/demo/demo-extension-supplement-notice.docx)을 쓴다.

```bash
git clone --branch main --single-branch https://github.com/rulrularla123/multicultural-families.git multicultural-demo
cd multicultural-demo
git switch --detach 78e8f27a778e78105657238cf7d48412ca55e1e5
git rev-parse --short HEAD
```

## 2. 백엔드와 DB 실행

저장소 루트에서 시작한다. Python 가상환경과 PostgreSQL 볼륨을 별도로 만든다. 아래 DB 계정은 저장소의 로컬 Compose 기본값이다.

```bash
cd backend
uv venv --python 3.12
uv pip install -e '.[dev]'
docker compose -p multicultural-dec01 up -d --wait db

export DATABASE_URL=postgresql+asyncpg://legal:legal@127.0.0.1:5433/legal
export LLM_FAKE=true
export LAW_SYNC_INTERVAL_HOURS=0

.venv/bin/alembic upgrade head
.venv/bin/python -m ingest load
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

다른 터미널에서 `curl -fsS http://127.0.0.1:8000/health`를 실행한다. `status: ok`, `llm_fake: true`, `documents: 11`, `provisions: 4396`, `chunks: 768`을 확인한다. 새 검증 DB는 임베딩을 생성하지 않아 `embedded: 0`이다. 법령 최신 판 확인 여부는 `laws_unchecked`와 `laws_checked_at`에서 별도로 확인한다.

## 3. 프론트엔드 실행

다른 터미널에서 저장소 루트를 연다.

```bash
cd frontend
npm ci
npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Chrome에서 `http://127.0.0.1:5173/`을 연다. 프론트엔드는 `http://127.0.0.1:8000/api/v1`에 연결한다. 브라우저에서 처음부터 재현할 때는 새 브라우저 프로필이나 시크릿 창을 사용한다.

## 4. 핵심 흐름 점검

| 기능 | 브라우저에서 할 일 | 기대 결과 |
| --- | --- | --- |
| 질문하기 (US-01·02) | 한국어를 선택하고 홈에서 “체류기간 연장은 언제까지 신청해야 하나요?”를 선택한다. 근거 조문이 표시되면 원문 보기로 이동한다. | 답변이 표시되고 연결된 조문의 한국어 원문을 확인할 수 있다. |
| 서류 분석 (US-03·04) | **새 서류 분석**에서 가상 DOCX를 선택한다. 개인화 질문의 선택지를 각 1개씩 고르고 **분석 시작**을 누른다. | 질문 화면을 거쳐 분석 결과와 다음 할 일이 표시된다. |
| 체크리스트 (US-05) | 분석 결과에서 준비 체크리스트를 체크한다. 체크가 표시되면 새로고침하고 **내 분석**에서 같은 서류를 다시 연다. | 체크한 항목이 유지된다. |
| 내 분석 (US-06) | **내 분석**에서 방금 분석한 서류를 찾는다. | 같은 브라우저에서는 분석 내역을 열 수 있다. 새 프로필은 별도 익명 사용자로 시작한다. |
| 법령 적재 (US-07) | 위 `/health` 응답을 확인한다. | 적재한 문서와 청크 수가 0보다 크다. |
| 언어 전환 (US-08) | 처음 연 창의 기본 언어를 확인한 뒤 **한국어**를 선택하고 새로고침한다. | 기본 언어는 베트남어이고 선택한 한국어가 유지된다. |

회귀 테스트는 같은 검증용 DB를 사용한다. 백엔드 실행 터미널의 환경변수를 유지한 상태에서 서버를 `Ctrl+C`로 정지하고 실행한다.

```bash
.venv/bin/ruff check app ingest tests scripts
TEST_DB=1 .venv/bin/python -m pytest -q
```

프론트엔드 폴더에서는 `npm run build`, `npm run lint`를 실행한다. 각각의 종료 상태와 경고를 기록한다.

## 5. 문제 확인과 종료

| 증상 | 먼저 확인할 곳 |
| --- | --- |
| DB 시작 실패 또는 5433 충돌 | `docker compose -p multicultural-dec01 ps`로 DB 상태를 보고, `docker compose -p multicultural-dec01 logs db`의 오류와 포트 사용 여부를 확인한다. |
| `/health`가 실패하거나 법령 수가 0 | `DATABASE_URL`이 검증 DB를 가리키는지 확인하고 마이그레이션·적재 로그를 본다. |
| 화면은 열리지만 요청 실패 | 백엔드의 `/health`와 두 서버의 주소·포트를 확인한다. 기본 CORS 허용 주소는 `http://127.0.0.1:5173`, `http://localhost:5173`이다. |
| 문서 선택 뒤 추출 실패 | 가상 DOCX를 먼저 사용한다. 텍스트가 있는 PDF와 DOCX를 지원하며 업로드 한도는 10MB다. |

서버 두 개를 `Ctrl+C`로 종료한 뒤 `backend/`에서 `docker compose -p multicultural-dec01 down`으로 이번 DB를 종료한다. 검증 데이터를 다시 사용하려면 볼륨을 유지한다.

## 6. 동결 기준과 발표 준비

- 동결 후보는 위 커밋의 질문·조문 조회, 서류 분석·체크리스트·내 분석, 법령 적재, VI/KO 전환까지다. 새 기능은 발표 이후로 넘기고, 시연을 막는 결함은 재현 경로를 남겨 수정 PR과 해당 회귀 테스트로 확인한다.
- 실제 모델 시연 준비는 [백엔드 실행 문서](../backend/README.md)를 따른다. `LLM_FAKE=false`, 서버의 `OPENAI_API_KEY`와 필요 시 `AZURE_TRANSLATOR_KEY`·`AZURE_TRANSLATOR_REGION`, 법령 요약·임베딩 생성 여부를 확인하고 시연할 질문과 가상 서류를 리허설한다.
- 팀원이 다른 PC에서 실행할 때 커밋, OS, Python·Node 버전, `/health`, 핵심 흐름의 성공·실패를 기록한다. PM은 팀 검토 후 동결 커밋을 확정하고, 최종 PR 병합 뒤 팀에 알린다. 각 팀원은 작업 브랜치의 변경을 먼저 정리하고 `main`에서 `git pull --ff-only` 후 커밋을 확인한다.

### 2026-12-01 점검 결과

- 백엔드 회귀 테스트와 새 DB 구성은 `e39dbc5`에서 실행했다. `78e8f27`에 병합된 #160은 프론트엔드의 서비스명과 로고를 바꿨다. 두 커밋 사이의 백엔드 파일은 동일하며, `78e8f27`에서 프론트엔드 빌드·린트와 아래 Chrome 흐름을 다시 확인했다.
- macOS 26.6.2(arm64)에서 새 복제본, Python 3.12.12 가상환경, Node.js 22.21.0, PostgreSQL 16 + pgvector 컨테이너로 실행했다. DB 마이그레이션 `0001`·`0002`와 법령 적재가 완료됐고, 백엔드 회귀 테스트 203개와 Ruff가 통과했다.
- 프론트엔드 빌드·린트가 통과했다. 빌드의 청크 크기 경고 1건과 린트 경고 4건을 기록했다.
- Chrome에서 질문 답변과 조문 원문, 가상 DOCX 분석, 체크리스트 3개 저장·새로고침 후 유지, 새 브라우저 프로필의 빈 분석 목록을 확인했다. 기본 화면은 베트남어로 표시되지만 HTML의 `lang` 값은 `ko`로 유지된다. 화면 언어 전환은 브라우저에서 확인했고, 페이지 언어 메타데이터는 수정 후보로 남겼다.
- 별도 PC에서의 실행, 실제 OpenAI·Azure 응답과 번역 품질, 최신 법령 판 확인·동기화는 이번 검증 범위에 포함되지 않았다. 검증 DB의 `laws_unchecked`는 11이고 `laws_checked_at`은 `null`이었다.

## 7. 데모 전 점검 (발표 당일 아침)

발표 장비에서 순서대로 확인한다. 하나라도 다르면 시연 전에 원인을 찾는다.

| 순서 | 확인 | 기대 결과 |
| --- | --- | --- |
| 1 | `git switch main && git pull --ff-only && git log --oneline -1` | 팀이 확정한 동결 커밋과 같다 |
| 2 | Docker 엔진 실행 후 `backend/`에서 `docker compose -p multicultural-dec01 up -d --wait db` | DB 컨테이너가 healthy |
| 3 | `curl -fsS http://127.0.0.1:8000/health` | `status: ok`, `documents: 11`, `provisions: 4396`, `chunks: 768` |
| 4 | 같은 응답의 `llm_fake` | 실제 모델로 시연하면 `false`, 대역으로 시연하면 `true`이고 화면에 `[DEV FAKE RESPONSE]`가 보인다는 것을 발표에서 먼저 말한다 |
| 5 | 같은 응답의 `embedded` | 실제 모델 시연이면 0보다 크다. 0이면 벡터 검색 없이 BM25·관계 확장만 쓴다 |
| 6 | 같은 응답의 `laws_unchecked`·`laws_checked_at` | 최신 판 확인을 했으면 `laws_checked_at`에 날짜가 있다. 안 했으면 근거 카드에 "최신 판 확인 필요"가 뜬다는 것을 알고 시연한다 |
| 7 | Chrome 시크릿 창으로 `http://127.0.0.1:5173/` | 기본 화면이 베트남어, "법률 자문·허가 아님" 안내가 보인다 |
| 8 | 4절 표의 질문 1개와 가상 DOCX 1개를 미리 한 번 실행 | 답변·근거 조문, 분석 결과·체크리스트가 끝까지 나온다 |
| 9 | 시연 파일 | [가상 안내문](../backend/data/demo/demo-extension-supplement-notice.docx)만 쓴다. 실제 서류·실명은 쓰지 않는다 |

## 8. 알려진 제한사항

발표의 "못 한 것"에 쓴다. 근거는 각 줄의 문서·기록이다.

| 제한 | 지금 상태 | 근거 |
| --- | --- | --- |
| 실제 모델 품질·시간 | 배포 주소에서 질문 1건·가상 서류 분석 1건만 실제 AI로 확인했다. 서류 분석은 약 115초 걸렸고 그중 AI 분석 단계가 약 87초였다. 그래서 분석 시간 제한을 90초에서 180초로 늘렸다(2026-12-02). 배포 주소에는 다시 배포하거나 서버 환경변수 `ANALYSIS_TIMEOUT_SECONDS=180`을 넣어야 반영된다. 답변 정확도·번역 품질은 평가셋으로 재지 않았다 | [배포 점검](decisions/deploy-readiness-2026-12-02.md) 2절 |
| 벡터 검색·쉬운 요약 | 로컬 검증 DB는 임베딩 0개다. 배포 서버는 임베딩 768개가 있다(2026-12-02 `/health`). 조문별 쉬운 요약은 배포 서버에도 아직 없다 | 2절 `/health`, [배포 점검](decisions/deploy-readiness-2026-12-02.md) 1절 |
| 법령 최신 판 | 로컬 검증 DB는 최신 판 확인을 실행하지 않아 `laws_unchecked`가 11, 배포 서버는 1이다 | 6절 점검 결과, 배포 `/health` |
| 개인정보 마스킹 범위 | 외국인등록번호·주민등록번호·여권번호·휴대전화번호 패턴만 가린다. 실명·주소는 가리지 않아 가상 서류만 쓴다 | [PRD 7절](PRD.md#7-상태와-llm의-역할) |
| 요청 제한 | 공개 데모 비용을 막는 분당 요청 제한이 익명 ID 기준이라 ID를 바꾸면 피할 수 있다. 실제 비용 상한은 OpenAI 계정 사용 한도로 막는다 | `backend/app/core/rate_limit.py`, [배포 점검](decisions/deploy-readiness-2026-12-02.md) 3절 |
| 서류 형식 | 글자가 있는 PDF·DOCX만 받는다. 스캔·사진 서류(OCR), 실제 서류 처리, 로그인, 체류 허가 판정은 MVP 범위 밖이다 | [mvp-scope.md](decisions/mvp-scope.md) |
| 화면 | 휴대폰 폭은 확인하지 않았다. 개인 상황 질문의 "분석 시작" 버튼은 답하기 전에도 눌리며, 누르면 빠진 질문을 표시한다 | `backend/scripts/check_ui_flow.py` 결과 |
| 배포 | https://moabom-ten.vercel.app 에 팀원이 Vercel로 배포했다(2026-12-02). 배포 코드였던 `fix/large-scale-fixes`는 #174로 `main`에 통합됐다. 이 저장소는 Vercel에 연결돼 있지 않아 `main`이 바뀌어도 자동 배포되지 않는다 | [배포 점검](decisions/deploy-readiness-2026-12-02.md) |
