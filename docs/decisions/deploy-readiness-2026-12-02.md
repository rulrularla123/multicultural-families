# 배포 점검 (2026-12-02)

- 작성: 김태후 (Claude Code 보조)
- 배포: 팀원이 Vercel로 배포했다. 김태후는 배포하지 않았고 확인만 했다.
- 주소: **https://moabom-ten.vercel.app**

## 1. 배포 상태

| 확인 (2026-12-02 오후) | 결과 |
| --- | --- |
| 화면 `/` | 200, 제목 "모아봄", `server: Vercel` |
| `/health` | 200, `status: ok`, 문서 11·조문 4,396·청크 768·**임베딩 768**, **`llm_fake: false`**, `laws_unchecked: 1`, 자동 동기화 꺼짐(`interval_hours: 0`) |
| `/api/v1/provisions` | 있는 조문 200, 없는 조문 404 |
| `/api/v1/questions` 헤더 없이 | 400 (`X-Client-Id` 필수) |
| `/api/v1/usage/summary` 키 없이 | 403 (관리자 키 필수) |

- 화면과 API가 같은 주소를 쓴다(화면 번들의 서버 주소가 `/api/v1`).
- `X-Client-Id` 필수, 관리자 키, 화면 구성으로 보아 배포한 코드는 `main`이 아니라 김민건 브랜치 `fix/large-scale-fixes` 기준으로 보인다.
- 이 저장소에는 Vercel 설정 파일, GitHub 배포 기록, 저장소 홈페이지 주소가 없다. 배포 설정은 팀원 계정에 있다.

## 2. 실제 AI로 확인한 것

`backend/scripts/check_ui_flow.py`(#169)로 배포 주소에서 Chrome을 조작했다. 실제 AI 호출은 질문 1건, 가상 서류 분석 2건(첫 번째는 점검 스크립트가 결과를 기다리다 끝남)이다.

| 흐름 | 결과 |
| --- | --- |
| 첫 화면 | 베트남어 기본, 한국어 선택 후 새로고침해도 유지 |
| 질문 "체류기간 연장은 언제까지 신청해야 하나요?" | 결론 1문장 + 항목 3개, 근거 카드 3개 모두 "원문 확인됨·현행"(출입국관리법 제25조, 시행령 제31조, 제94조 벌칙), 확신도 높음 |
| 조문 원문 보기 | 원문·현행·관련 조문 표시 |
| 가상 안내문 업로드 → 질문 3개 → 분석 | 상태 `analyzing`(searching 10초 → analyzing 19초 → verifying 106초) → **`review` 115초**. 결과: 한 줄 요약, 꼭 확인 7·일반 4, 주의할 점, 확신도 낮음, 전문가 상담 권함 |

## 3. 아직 확인·결정을 기다리는 것

| # | 내용 | 누가 |
| --- | --- | --- |
| 1 | **배포한 커밋**: 어느 브랜치·커밋을 배포했는지. `main`과 다르면 발표·평가 때 "저장소 코드 = 배포 코드"가 아니다 | 배포한 팀원 |
| 2 | **`fix/large-scale-fixes` PR**: 배포 코드가 이 브랜치라면 PR로 올려 리뷰 후 `main`에 병합해야 저장소와 배포가 같아진다 | 김민건, 팀 |
| 3 | **비용 보호**: 공개 주소라 누구나 호출한다. 요청 제한이 익명 ID 기준이면 ID만 바꿔 피할 수 있다(`rate_limit.py` `_client_key`). OpenAI 사용 한도·결제 담당 확인 | 배포한 팀원, 팀 |
| 4 | **분석 시간**: AI 분석 단계가 약 87초로 제한 90초에 가까웠다. `main`의 기본값을 180초로 늘렸다(2026-12-02). 배포 주소에 반영하려면 다시 배포하거나 Vercel 환경변수 `ANALYSIS_TIMEOUT_SECONDS=180`을 넣는다. `fix/large-scale-fixes`의 `chat_timeout_seconds`(90)·`intake_timeout_seconds`(45)도 함께 볼 것. Vercel 함수 실행 시간 한도가 이보다 짧으면 그 한도가 먼저 걸린다 | 배포한 팀원 |
| 5 | **DB 위치·비밀번호**: 배포 DB가 어디에 있는지, 로컬 기본 비밀번호(`legal`)를 쓰지 않는지 | 배포한 팀원 |
| 6 | **법령 1개 최신 판 미확인**: `laws_unchecked: 1`. 근거 카드에 "최신 판 확인 필요"가 뜰 수 있다 | 배포한 팀원 |

## 4. 배포 전에 로컬에서 확인한 것 (참고)

배포 전 `fix/large-scale-fixes`(`b6b3c2f`)를 별도 작업 폴더에서 `LLM_FAKE=true docker compose -p moabom-deploycheck up -d --build --wait`로 띄웠다(확인 뒤 `down -v`).

- 컨테이너 `db`·`backend`·`frontend` healthy, nginx 경유 `/health`·스트리밍 정상
- `check_api_flow.py --base http://127.0.0.1:8080` 45/46. 실패 1건은 서류 API 분당 10회 제한 429
- 그 compose 구성의 문제: `backend.environment`에 `OPENAI_API_KEY`·`AZURE_TRANSLATOR_KEY`·`ADMIN_API_KEY`가 없음, DB 비밀번호 `legal` 고정, 서버 8000 포트 공개, HTTPS 없음. Vercel 배포에는 이 compose를 쓰지 않은 것으로 보이며 HTTPS는 Vercel이 제공한다.
