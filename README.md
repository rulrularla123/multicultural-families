# 모아봄 (다문화가족 체류 AI 도우미)

**베트남 결혼이민자가 체류(F-6) 질문과 받은 안내문을 한국 법령 근거와 함께 베트남어로 바로 이해하도록 돕는 웹 서비스입니다.**

> 법률 정보 제공 서비스이며 법률 자문이나 체류 허가가 아닙니다. 중요한 결정 전에는 외국인종합안내센터(☎ 1345)에 문의하세요.

## 배포 주소

**https://moabom-ten.vercel.app**

| 항목 | 주소 |
| --- | --- |
| 서비스 화면 | https://moabom-ten.vercel.app |
| 서버 상태 확인 | https://moabom-ten.vercel.app/health |

- Vercel에 배포했습니다(2026-12-02). 실제 AI(OpenAI)가 연결돼 있어 질문·분석마다 비용이 듭니다. 시연용 가상 서류만 올려 주세요.
- 서류를 올린 뒤 상황 질문이 나오기까지 30~40초, 답변 후 분석 결과까지 1~2분 걸립니다(2026-12-07 데모 서류 업로드 2회 측정: 41.8초, 31.3초). 배포 상태와 남은 확인 사항은 [배포 점검](docs/decisions/deploy-readiness-2026-12-02.md)에 있습니다.

## 데모 계정

**계정이 필요 없습니다.** 로그인·회원가입 없이 바로 씁니다. 브라우저가 처음 열릴 때 익명 ID를 만들어 내 분석 건을 구분하므로, 다른 브라우저·시크릿 창에서는 분석 목록이 따로 보입니다.

- 서류 분석 체험용 파일: [가상 체류기간 연장 보완 안내문 (DOCX)](backend/data/demo/demo-extension-supplement-notice.docx)
- 이 파일은 가상 문서이며 마스킹을 보여 주기 위한 가짜 번호만 들어 있습니다. 실제 서류나 실명이 들어간 파일은 올리지 마세요. 번호는 가리지만 이름·주소는 가리지 않습니다.

## 스크린샷

| 질문하기 | 서류 분석 결과 |
| --- | --- |
| ![질문 답변과 근거 조문 카드](docs/images/02-chat-ko.png) | ![서류 분석 결과와 준비 체크리스트](docs/images/04-result-ko.png) |
| **조문 원문** | **서류 분석 질문** |
| ![조문 원문과 관련 조문](docs/images/05-provision-ko.png) | ![개인 상황 질문](docs/images/03-questions-ko.png) |

화면은 2026-12-02 배포 주소에서 실제 AI로 가상 안내문을 분석해 찍었습니다. 첫 화면은 베트남어가 기본입니다([베트남어 홈](docs/images/01-home-vi.png)).

## 핵심 흐름

### 1. 질문하기

1. 베트남어나 한국어로 체류 질문을 입력합니다. 질문 속 외국인등록번호·여권번호·전화번호는 서버가 AI에 보내기 전에 가립니다.
2. 서버가 질문을 한국 법령 용어로 바꿔 검색하고, 관련 조문과 위임된 시행령·시행규칙 조문까지 모읍니다.
3. 화면 언어(기본 베트남어)로 답변이 생성되는 대로 나타납니다.
4. 답변이 인용한 조문은 코드로 다시 확인합니다(실제 조문인지, 현행인지, 원문과 같은지). 확인한 근거는 한국어 원문 카드로 붙습니다.
5. 근거 카드를 누르면 조문 원문, 시행일·현행 여부, 관련 조문, 국가법령정보센터 링크를 봅니다.

### 2. 서류 분석하기

```
업로드됨 → 질문 대기 → 분석중 → 결과 확인 ⇄ 완료
                          ↘ 분석 실패 → (다시 시도) → 분석중
업로드됨·질문 대기·분석중·결과 확인 → 취소됨
```

1. 받은 안내문(PDF·DOCX, 10MB 이하)을 올립니다. 브라우저 안에서 글자를 읽고 번호를 가린 뒤 **글자만** 서버로 보냅니다. 원본 파일과 파일명은 보내지 않습니다.
2. 서비스가 서류 종류와 요약을 파악하고, 내 상황을 묻는 쉬운 질문 3~5개를 냅니다.
3. 질문에 답하고 분석을 시작하면, 서류 내용을 법령과 대조해 **꼭 확인 / 주의 / 일반**으로 나누고 주의점(기한·누락·위험)과 근거 조문, 다음 행동을 보여 줍니다.
4. 다음 행동 체크리스트를 하나씩 체크해 모두 끝내면 완료됩니다. 체크는 저장되어 다시 열어도 남습니다.
5. 내 분석 목록에서 건을 다시 열거나 취소·삭제합니다.

체류 허가 가능성이나 개별 사건의 결론은 판단하지 않습니다. 판단이 필요하면 전문가·출입국 상담(1345)을 안내합니다.

### 세부 주제 필수 조건

| 조건 | 우리 주제에서는 | 자세히 |
| --- | --- | --- |
| LLM이 서비스 기능 안에서 쓰인다 | OpenAI로 질의 재작성, 답변·서류 분석 생성. 인용 조문은 코드로 검증 | [PRD 7절](docs/PRD.md#7-상태와-llm의-역할) |
| 핵심 대상에 상태 전이가 있다 | 서류 분석 건: 업로드됨 → 질문 대기 → 분석중 → 결과 확인 → 완료 (분석 실패·취소 포함) | [user-flows.md](docs/requirements/user-flows.md), [DATA-MODEL](docs/DATA-MODEL.md) |

## 로컬 실행 (개발자용)

<details>
<summary>펼쳐서 보기</summary>

Python 3.12, Docker, Node.js가 필요합니다. 새 폴더에서 처음부터 실행하고 핵심 흐름을 점검하는 전체 절차, 발표 전 점검표, 알려진 제한사항은 [RUNBOOK](docs/RUNBOOK.md)에 있습니다. 환경변수 이름은 [.env.example](.env.example)을 `backend/.env`로 복사해 채웁니다.

서버 (저장소 루트에서):

```bash
cd backend
python3.12 -m venv .venv
.venv/bin/pip install -e '.[dev]'
docker compose up -d db
.venv/bin/alembic upgrade head
.venv/bin/python -m ingest load
LLM_FAKE=true .venv/bin/uvicorn app.main:app --reload --port 8000
```

화면 (다른 터미널, 저장소 루트에서):

```bash
cd frontend
npm install
npm run dev
```

- 화면 `http://localhost:5173`, 서버 상태 `http://127.0.0.1:8000/health`. DB는 PostgreSQL 16 + pgvector, 호스트 포트 5433입니다.
- `LLM_FAKE=true`는 키 없이 흐름만 확인하는 개발용 응답입니다. 실제 AI 연결은 서버의 `OPENAI_API_KEY`, 법령 번역은 `AZURE_TRANSLATOR_KEY`가 필요합니다. 자세한 설정은 [백엔드 실행 안내](backend/README.md)를 따릅니다.
- 테스트: `cd backend && TEST_DB=1 .venv/bin/pytest -q`, 화면은 `npm run build`·`npm run lint`·`npm test`(Vitest).
- Docker로 DB·서버·화면을 한 번에 띄우기: 저장소 루트에서 `LLM_FAKE=true docker compose up -d --build` → 화면 `http://localhost:8080` (nginx가 `/api/`·`/health`를 서버로 넘김). 화면의 서버 주소는 `frontend/.env.example`의 `VITE_API_BASE_URL`로 바꾼다.

</details>

## 문서 지도

이 저장소 읽는 법

- 무엇을 왜 만들었나 → [docs/PRD.md](docs/PRD.md)
- 어떻게 판단했나 → [docs/decisions/](docs/decisions/)
- AI를 어떻게 통제했나 → [CLAUDE.md](CLAUDE.md), [.claude/](.claude/), [docs/domain/ai-check-log.md](docs/domain/ai-check-log.md)
- 어떻게 실행하고 시연 전에 무엇을 점검하나 → [docs/RUNBOOK.md](docs/RUNBOOK.md)

| 문서 | 내용 |
| --- | --- |
| [docs/PRD.md](docs/PRD.md) | 무엇을, 왜 만드는지 |
| [docs/requirements/user-flows.md](docs/requirements/user-flows.md) | 질문하기·서류 분석하기 흐름 |
| [docs/requirements/backlog.md](docs/requirements/backlog.md) | 스토리 US-01~US-08과 인수 조건 (US-09는 제외) |
| [docs/decisions/mvp-scope.md](docs/decisions/mvp-scope.md) | MVP 포함·제외, 다루는 법령 |
| [docs/STACK.md](docs/STACK.md) | 기술 스택과 이유 |
| [docs/DATA-MODEL.md](docs/DATA-MODEL.md) | 법령·서류 분석 건 데이터와 상태값 |
| [docs/API.md](docs/API.md) | 화면과 서버의 약속 |
| [docs/DESIGN.md](docs/DESIGN.md) | 화면 목록, 토큰, 상태 표시 |
| [docs/CODE-STYLE.md](docs/CODE-STYLE.md) | 코딩 규칙, 폴더 구조 |
| [docs/RUNBOOK.md](docs/RUNBOOK.md) | 실행·점검 절차, 데모 전 점검, 알려진 제한사항 |
| [docs/domain/](docs/domain/) | 도메인 조사 (용어, 사람·흐름, 규칙), AI 확인 기록 |
| [docs/team/](docs/team/) | 역할, 작업 규칙 |
| [인수인계](docs/decisions/handoff-2026-11-09.md) | 최신 개발 방향과 작성 당시 작업 목록 |
| [문서 정합성·남은 결정](docs/decisions/handoff-alignment-2026-11-10.md) | main 반영 상태, 미정 항목과 해결안 |
| `logs/` | 일일 기록, 개인 회고 |

현재 구현은 2026-11-09 인수인계와 PRD v2.0을 기준으로 합니다. `docs/domain/`, `docs/interview/`, `docs/proposal/`와 이전 결정·회고는 당시 조사·제안·실행 기록입니다. 그 안의 담당자 승인 흐름·MySQL·Gemini·예전 US 번호를 현재 요구사항으로 적용하지 않습니다.

## 팀과 작업 규칙

| 항목 | 내용 |
| --- | --- |
| 저장소 | multicultural-families |
| 배정받은 큰 도메인 | 다문화 가정의 한국 생활·법률·제도 정보 이용 |
| 팀원과 역할 | [docs/team/roles.md](docs/team/roles.md) |
| 기술 | React·TypeScript(Vite) · FastAPI · PostgreSQL + pgvector · OpenAI · Azure Translator |

- main에 바로 커밋하지 않습니다. 브랜치 → PR → 팀원 1명 이상 승인 → 병합.
- 커밋 메시지는 `종류: 내용` 형식의 한국어 (`docs`·`feat`·`fix`·`test`·`logs`).
