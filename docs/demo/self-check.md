# 발표 전 자기 점검

- 작성일: 2026-12-08
- 팀명: 함께살이 (서비스 이름: 모아봄)
- 질문은 `demo-reviewer` 지침(`.claude/agents/demo-reviewer.md`)으로 받았다. 팀 질문과 권길현 개인 질문은 에이전트 파일을 만든 세션에서 새 에이전트가 아직 불러와지지 않아, 같은 지침 본문을 넣은 읽기 전용 Explore 에이전트로 돌렸다. 나머지 팀원 개인 질문은 `demo-reviewer`로 받았다. `demo-reviewer`에는 Bash가 없어 각자의 `git log --stat`을 파일로 뽑아 함께 읽게 했다. 질문은 받은 그대로 옮겼다.
- 답·근거·자신 있나 칸은 각자 직접 쓴다.

## 1. 팀 질문

### ① 발표 내용 (`docs/demo/`, `README.md`)

| # | 질문 | 우리 답 (2~3문장) | 근거 | 자신 있나 |
| --- | --- | --- | --- | --- |
| 1 | 실제 사용자 평가가 없고 질문 평가셋도 "10~20개로 확대"가 다음 단계로 남아 있습니다. 그렇다면 지금 시점에 "베트남어 5줄 답변이 맞다"는 것을 무엇으로 확인했고, 테스트 222개가 확인하는 범위와 답변 품질 사이의 간격을 어떻게 설명하시겠습니까? (근거: `docs/demo/slides.md` 9장 L96, 6장 L63-65, 7장 L75) | 테스트 222개는 동작을 보고, 답변 품질은 실제 질문 몇 개로만 확인했습니다. 그래서 평가셋 확대를 '못 한 것'에 넣었습니다. | `logs/daily/2026-11-10-권길현.md` 근거 절, `backend/app/generation/answer.py` 규칙 7(5줄), 발표 9장 | 애매함 |
| 2 | 번호(외국인등록·여권·전화)는 가리지만 이름·주소는 가리지 않는다고 적혀 있습니다. 개인정보 보호를 "AI 통제"의 핵심으로 발표하면서 가리는 대상의 경계를 번호까지로 정한 기준은 무엇이고, 실제 안내문이 올라왔을 때 그 경계가 어떤 위험을 남깁니까? (근거: `README.md` L24, L40, L54; `docs/demo/slides.md` 8장 L91) | 번호는 형식이 있어 확실히 잡히지만 이름·주소는 아닙니다. 그래서 가상 서류만 쓰게 안내하고, 실제 서류의 이름·주소 노출은 남은 위험입니다. | `backend/app/common/identity_patterns.py`, `frontend/src/documents/prepareUpload.ts`, backlog US-03 업로드 안내 조건, `docs/RUNBOOK.md` 8절 | 네 |
| 3 | 사용자의 베트남어 질문을 LLM이 한국 법령 용어로 바꿔 검색한다고 했는데, 이 재작성 단계에서 질문 의도가 틀리게 바뀌면 이후의 "인용 조문 코드 검증(존재·현행·일치)"은 그 오류를 어떻게 잡아내거나 못 잡아냅니까? 검증이 "조문이 진짜인가"와 "질문에 맞는 조문인가" 중 어느 쪽을 보장하는지 설명해 주십시오. (근거: `README.md` L41-43, L66; `docs/demo/slides.md` 8장 L91, 9장 L95) | 검증은 '진짜·현행·원문 일치'만 보장하고 '질문에 맞는 조문인지'는 보장하지 않습니다. 그건 원문 카드와 평가셋으로 봐야 합니다. | `backend/app/services/qa.py` `_verify`·재생성 흐름, `backend/app/generation/verify.py`, API.md 1절 | 애매함 |
| 4 | 같은 F-6라도 혼인 상황(가·나·다목)에 따라 서류가 달라진다는 것을 문제로 제시했고, 동시에 "개별 사건의 결론은 판단하지 않는다"고 했습니다. 상황 질문 3~5개로 체크리스트를 "맞춤"으로 만드는 일과 개별 판단을 하지 않는 일 사이의 선을 서비스는 구체적으로 어디에 긋고 있습니까? (근거: `docs/demo/slides.md` 2장 L25, 1장 L12; `README.md` L55-56, L60) | 상황 질문은 어떤 서류·할 일이 해당되는지 고르는 데만 씁니다. 허가 여부는 말하지 않고, 판단이 필요하면 1345로 안내합니다. | `backend/app/generation/answer.py` 규칙 6, API.md 3절 `result.needs_expert`, backlog US-04 (LLM) 확신도 조건 | 네 |
| 5 | 발표 6장의 #153 사례는 "재현 2건 포함 196건 통과", 7장은 "222개 전체 통과(12-07)"로 적혀 있고, 법령 번역은 Azure Translator 무료(F0)에 장애 시 원문 유지로 설계했습니다. 배포 서비스에서 무료 한도를 넘기는 상황이 실제로 얼마나 자주 생길 것으로 보며, 그때 베트남어 사용자가 한국어 원문만 받게 되는 경험을 어떻게 평가하고 있습니까? 또 테스트 수치들이 서로 다른 시점의 것이라면 발표의 "222개로 확인"은 어떤 상태를 가리킵니까? (근거: `docs/demo/slides.md` 5장 L56-58, 6장 L67, 7장 L75; `README.md` L16-17) | 검증된 인용만 번역해서 시연 규모로는 한도에 안 닿는다고 봤지만 재 보진 않았습니다. 넘으면 한국어 원문만 남고, 222개는 12-07 main 기준입니다. | `backend/app/translation.py`, `logs/daily/2026-11-17-이주환.md`(200만 자), API.md 1절 `translation_status`, 발표 6·7장 | 못 하겠음 |

### ② 인수 조건과 테스트 (`backlog.md`, `backend/tests/`)

| # | 질문 | 우리 답 (2~3문장) | 근거 | 자신 있나 |
| --- | --- | --- | --- | --- |
| 6 | US-07 아래 "검증 결과"에는 HTTP 500 모의 테스트에서 "다음 법령 수집은 중단됐다"고 적혀 있고, 최신 판 확인과 동기화는 "이번 검증에 포함되지 않았다"고 적혀 있습니다. 그런데 바로 위 인수 조건 중 "(실패) 오류 난 법령은 건너뛴다"와 `current/upcoming/outdated/unknown` 판정, 동기화 조건은 모두 체크돼 있습니다. 두 기록 중 어느 쪽이 지금 상태이고, 체크를 언제 어떤 근거로 바꿨는지 문서만 보고 어떻게 알 수 있습니까? (근거: `backlog.md` US-07 인수 조건과 "검증 결과" 세 번째 항목, `backend/tests/test_legalize_kr.py:15`, `backend/tests/test_law_versions.py:73`, `:138`) | | | 네 / 애매함 / 못 하겠음 |
| 7 | US-04의 "(LLM) 인용 조문은 US-01과 같은 방식으로 검증한다"는 체크돼 있습니다. 그런데 그 기준이 되는 US-01의 "인용이 맞지 않으면 한 번 다시 생성하고, 그래도 맞지 않으면 '원문 확인 필요'로 표시한다"는 체크되지 않았습니다. 기준 조건이 확인되지 않았는데 그것을 따르는 조건을 확인됐다고 판단한 논리는 무엇이고, 두 테스트 파일이 검증하는 "같은 방식"은 정확히 어떤 동작입니까? (근거: `backlog.md` US-01 세 번째 조건(미체크), US-04 "(LLM) 인용 조문" 조건(체크), `backend/tests/test_chat_guards.py:91`, `:101`, `backend/tests/test_us04_us05_analysis.py:214`, `:232`, `:264`) | | | 네 / 애매함 / 못 하겠음 |
| 8 | 마스킹 테스트의 `llm_calls` 픽스처는 `app.llm_fake`의 `parse`·`parse_stream`·`complete`만 감싸서 기록합니다. conftest는 모든 테스트에서 `LLM_FAKE=true`를 강제합니다. 그렇다면 "(LLM) 마스킹한 질문만 LLM에 보낸다"와 "원본 파일과 익명 ID는 들어가지 않는다"가 실제 LLM 클라이언트 경로에서도 지켜진다는 것은 무엇으로 확인했습니까? (근거: `backend/tests/test_answers_masking_us03.py:35-51`, `backend/tests/conftest.py:7`, `backend/tests/test_acceptance_regression.py:220`, `:406`, `backlog.md` US-01·US-03 (LLM) 조건) | 가짜 LLM 테스트로는 번호와 익명 ID가 프롬프트에 안 들어가는 것까지 확인했고, 실제 경로도 같은 코드로 마스킹한 뒤 `llm.py`에서만 OpenAI로 갈립니다. 실제 OpenAI로 나간 요청 본문을 직접 잡아 본 적은 없습니다. | `backend/app/llm.py`, `backend/tests/test_acceptance_regression.py` 201~232행, `frontend/src/documents/prepareUpload.ts` 99~108행 | |
| 9 | 권한 구분은 브라우저가 스스로 만든 `X-Client-Id` 하나에 기대고 있고, 서버는 길이가 8~64자인지만 봅니다. 테스트는 ID가 없거나 짧으면 400, 다른 ID로 요청하면 404인지를 확인하지만, ID가 노출되거나 추측된 경우는 다루지 않습니다. 이 ID가 노출되거나 추측됐을 때 다른 사람의 서류 분석 건에 접근하는 경우는 어떻게 다루기로 했고, 그 판단을 공통 조건의 "다른 익명 ID의 분석 건은 보이지 않는다"와 어떻게 연결해서 설명하겠습니까? (근거: `backend/app/api/v1/deps.py:11`, `:23`, `backend/tests/test_acceptance_regression.py:314`, `backend/tests/test_documents_api.py:28-31`, `backend/tests/test_streaming_and_security.py:84`, `:131`, `backlog.md` 공통 조건 첫 항목) | - 로그인 없는 서비스라 브라우저 첫 생성 UUID(localStorage)를 X-Client-Id로 전송함. ID 없음·8자 미만은 400, 타 ID 접근은 SQL client_id 일치 조건으로 404 차단<br>- 다만 UUID가 유출·추측될 경우 서버가 본인 여부를 추가 검증할 수단은 없음<br>- 인증 미구현 대신 실제 서류·실명 업로드를 막고 가상 서류만 쓰도록 화면 안내 | backend/app/api/v1/deps.py 11·23행, backend/app/services/documents.py 108-128행, test_documents_api.py 28-31행, test_acceptance_regression.py 314행, test_streaming_and_security.py 84·131·178-236행 | 애매함 |
| 10 | US-06 "삭제하면 파일·추출 텍스트·결과가 지워진다"는 체크돼 있습니다. 그런데 테스트가 확인하는 것은 삭제 뒤 GET이 404를 돌려주는지, 목록에서 빠지는지, 미해결 질문 행이 0개인지이고, 분석 건의 본문·결과가 DB에서 없어졌는지 직접 세는 테스트는 없습니다. 또 체크의 근거가 된 테스트 대부분이 `@pytest.mark.db`라서 `TEST_DB=1`이 아니면 건너뜁니다. 저장된 본문과 결과가 DB에서 실제로 없어졌다는 것은 무엇으로 확인했고, 로컬에서 DB 없이 테스트를 돌린 사람은 어떤 조건이 실제로 검증됐는지 어떻게 구분합니까? (근거: `backlog.md` US-06 세 번째 조건, `backend/tests/test_documents_api.py:96-97`, `backend/tests/test_acceptance_regression.py:366`, `:379`, `backend/tests/test_streaming_and_security.py:178`, `backend/tests/conftest.py:28-35`, `.github/workflows/backend-tests.yml:55` `TEST_DB: '1'`) | 본문과 결과는 `analyses` 한 행에 있어서 삭제하면 같이 지워지지만, 테스트는 404·목록·미해결 질문 0건까지만 보고 DB 행을 직접 세진 않습니다. DB 없이 돌리면 `db` 테스트는 skipped로 나오고, 실제 확인은 `TEST_DB=1`로 도는 CI 결과입니다. | `backend/app/services/documents.py` 137~143행, `backend/tests/conftest.py` 28~35행 | |

### ③ 제한사항 (`docs/RUNBOOK.md` 8절과 발표 자료 비교)

| # | 질문 | 우리 답 (2~3문장) | 근거 | 자신 있나 |
| --- | --- | --- | --- | --- |
| 11 | 발표에서는 개인정보 번호를 브라우저에서 먼저 가린 뒤에만 AI에 보낸다고 했습니다. 그런데 운영 문서에는 실명과 주소는 가리지 않는다고 적혀 있고, 이 내용은 발표의 '못 한 것'에 없습니다. 실제 사용자가 자기 서류를 올리면 어떤 정보가 AI 서버까지 가게 되나요? 지금의 마스킹 범위가 '개인정보 보호'라는 발표 표현과 맞는다고 판단한 기준은 무엇인가요? (근거: `docs/demo/slides.md` 15행, 91행, 94~97행 ↔ `docs/RUNBOOK.md` 8절 '개인정보 마스킹 범위' 행) | - 등록번호·여권번호·전화번호처럼 고정 형식 번호만 정규식으로 마스킹 가능해 거기까지로 범위 제한<br>- 실명·주소는 패턴 특정이 안 돼 마스킹하지 못하며, 실제 서류 업로드 시 LLM 서버로 그대로 전달됨<br>- 업로드 화면에 '이름·주소 미마스킹·가상 서류 사용' 안내를 두었으나, 발표 '못 한 것' 항목 누락분은 오늘 6단계에서 보완 필요 | backend/app/common/identity_patterns.py 1-24행, frontend/src/documents/prepareUpload.ts 9-15행, Upload.tsx 43행(i18n.ts 140행), PRD.md 7절 112-115행, RUNBOOK.md 8절 개인정보 마스킹 범위 | 애매함 |
| 12 | 발표 첫 장은 답변에 근거 조문의 '현행 여부'를 붙인다고 소개했습니다. 하지만 운영 문서를 보면 최신 판인지 확인하지 않은 법령이 배포 서버에 1개, 로컬 검증 DB에 11개 남아 있습니다. 조문별 쉬운 요약은 배포 서버에도 없고, 로컬 DB의 임베딩은 0개입니다. 그렇다면 확인하지 않은 법령의 조문이 인용될 때 사용자 화면에는 '현행 여부'가 어떻게 표시되나요? 자동 테스트 222개를 돌린 환경에서 벡터 검색이 실제로 검증됐다고 말할 수 있는 근거는 무엇인가요? (근거: `docs/demo/slides.md` 13행, 56행, 75행 ↔ `docs/RUNBOOK.md` 120~121행 '벡터 검색·쉬운 요약'·'법령 최신 판' 행) | 근거 카드에는 저장된 판 기준 '현행'과 함께 '최신 판 확인 필요'가 붙습니다. 222개는 `LLM_FAKE=true` 결과라 벡터 검색은 검증하지 않았고, 12-08 배포 `/health`에서 임베딩 768개만 확인했습니다. | `frontend/src/components/CitationCard.tsx`, `backend/tests/conftest.py`, 배포 `/health` | |
| 13 | 발표의 '못 한 것'은 실제 사용자 평가와 평가셋 확대(응답 시간 실측)를 말합니다. 하지만 운영 문서에는 배포 주소에서 실제 AI로 확인한 것이 질문 1건과 서류 분석 1건뿐이라고 되어 있습니다. 그 서류 분석은 약 115초가 걸렸고, 늘린 시간 제한 180초는 다시 배포하거나 서버 환경변수 `ANALYSIS_TIMEOUT_SECONDS=180`을 넣어야 반영됩니다. 분당 요청 제한은 발표 대본의 질의응답 대비에는 있지만, 익명 ID만 바꾸면 피할 수 있다는 점은 발표 자료 어디에도 없습니다. 7분 시연, 특히 '일부러 실패 2분'을 공개 배포 주소에서 할 때 지금 배포본에 어떤 시간 제한이 걸려 있는지는 어떻게 확인했나요? 180초 반영 문제와 요청 제한 우회를 발표에서 말하지 않기로 한 판단 기준은 무엇인가요? (근거: `docs/demo/slides.md` 96행, 98행, `docs/DEMO-PRESENTATION.md` 77행·126행 ↔ `docs/RUNBOOK.md` 119행 '실제 모델 품질·시간', 123행 '요청 제한', 126행 '배포') | 배포본에 180초가 들어갔는지는 확인하지 못했습니다. `/health`에 시간 제한 값이 나오지 않고, 배포는 팀원이 해서 환경변수를 볼 수 없습니다. 요청 제한 우회는 RUNBOOK 8절에만 있고 발표에서 빠진 건 판단이 아니라 누락이라, '못 한 것'에 넣어야 합니다. | `backend/app/core/config.py` 19행(기본 180.0), 배포 `/health` 12-08 조회(시간 제한 항목 없음, `llm_fake=false`), `docs/RUNBOOK.md` 8절 요청 제한·배포 행, `backend/app/core/rate_limit.py` `_client_key`, `logs/daily/2026-12-02-김태후.md` | 못 하겠음 (배포 담당 확인 필요) |

## 2. 개인 질문

### 권길현 (Hyun731)

| # | 질문 | 내 답 | 근거 | 자신 있나 |
| --- | --- | --- | --- | --- |
| 1 | `alignment_errors`는 본문에 번호가 하나도 없거나, 짝이 되는 인용이 없는 번호가 있을 때만 재생성을 시킵니다. 재생성 뒤에도 안 맞으면 답변 전체를 "근거 확인 실패" 안내로 바꿉니다. 그래서 `align_citations`의 "표시만 지우는" 분기는 실제 흐름에서 타지 않습니다. 그런데 번호가 아예 붙지 않은 문장은 검사하지 않습니다. 답변 지침의 "모든 법적 진술에는 인용을 단다"는 규칙은 무엇으로 지켜진다고 말할 수 있나요? 번호 없는 문장은 화면에서 근거 있는 문장과 어떻게 구분되나요? (근거: `backend/app/generation/citations.py` 14-25행 `alignment_errors`, 28행 `align_citations`; `backend/app/services/qa.py` 141-142행, 163-172행, 175행; `backend/app/generation/answer.py` 37행 규칙 2; 커밋 8b5ce24, e6e008a) | 번호 없는 문장은 검사하지 않는 게 맞습니다. 짝 없는 번호는 재생성하고, 그래도 안 맞으면 답 전체를 근거 확인 실패로 바꿉니다. | `backend/app/services/qa.py` 140~175행(재생성 → `citation_unverified` → `align_citations`), `backend/app/generation/citations.py` 14·28행 | 애매함 |
| 2 | `add_sanctions`는 벌칙·과태료 조문을 최대 2개 넣고, 자리가 모자라면 선택된 조(검색·그래프로 찾은 조) 중 점수가 가장 낮은 것부터 뺍니다. 일주일 뒤(11-17) 답변 지침은 인용을 최대 4개로, 답변을 5줄 이내로 줄였습니다. 벌칙 조문 때문에 질문의 핵심 조문이 빠지거나 인용 칸을 차지하는 경우는 어떤 기준과 어떤 실제 질문으로 확인했나요? 벌칙 조문을 조문 경로의 '벌칙'·'과태료'·'범칙금' 글자로만 찾는 방식은 어떤 경우에 빠뜨리거나 잘못 고를 수 있나요? (근거: `backend/app/retrieval/pipeline.py` 25행 `MAX_SANCTION = 2`, 46행, 86~94행 `add_sanctions`, 230·232·251행 호출; `backend/app/generation/answer.py` 37행, 44행; 커밋 8b5ce24(11-10), addfa40(11-17); `logs/daily/2026-11-10-권길현.md` 34행) | 제98조가 안 잡혀서 넣었고, 확인한 실제 질문은 하나뿐입니다. '벌칙' 글자로 찾아서 강제퇴거·출국명령 조문은 빠집니다. | `backend/app/retrieval/pipeline.py` `SANCTION_SQL`·`add_sanctions`, `backend/tests/test_select.py`, `logs/daily/2026-11-10-권길현.md` | 못 하겠음 |
| 3 | `test_us06_cancel_uploaded_while_waiting_for_questions`는 `run_intake`를 바꿔 질문 생성을 멈춰 두고, 그 사이에 취소한 뒤 다시 진행시킵니다. 이 테스트가 재현하는 취소와 질문 생성의 순서는 정확히 무엇인가요? 질문 생성이 끝났지만 아직 저장되기 전에 취소가 들어오는 경우처럼 이 테스트가 통과해도 확인되지 않는 순서는 무엇이고, 그런 경우에는 무엇을 근거로 "늦게 생성된 질문은 저장되지 않는다"고 말할 수 있나요? (근거: `backend/tests/test_acceptance_regression.py` 323행, 330행, 335행, 349행; 커밋 7509dcf; `logs/daily/2026-11-23-Hyun731.md` US-06 항목) | 생성 시작 전에 취소하는 순서만 재현합니다. 저장 직전 취소는 `WHERE status = 'uploaded'` 조건이 막는다는 게 근거입니다. | `backend/tests/test_acceptance_regression.py` 323행, `backend/app/services/documents.py` 181~186행 `UPDATE … WHERE id = :id AND status = 'uploaded'` | 네 |
| 4 | 방금 본 화면이 어느 파일에서 처리되나요? (꼭 받아야 할 질문) | 결과 화면은 `Result.tsx`, 2초 폴링은 `DocumentFlow.tsx`, 서버는 `services/documents.py`의 `get_analysis`입니다. | `frontend/src/screens/Result.tsx` 66·82행, `frontend/src/screens/DocumentFlow.tsx` 11·29·101행 | 네 |
| 5 | 본인이 쓴 테스트 하나가 어떤 잘못된 구현을 잡아내나요? (꼭 받아야 할 질문) | 저장 SQL에서 `status = 'uploaded'` 조건을 빼먹은 구현을 잡습니다. 12-08에 조건을 지우고 돌리니 `'questions' == 'canceled'`로 실패했고, 되돌리니 통과했습니다. | `backend/tests/test_acceptance_regression.py` 349~353행, `backend/app/services/documents.py` 183행 | 네 |

### 김민건 (rulrularla123)

| # | 질문 | 내 답 | 근거 | 자신 있나 |
| --- | --- | --- | --- | --- |
| 1 | 11월 24일 기록에는 "두 번째에도 검증되지 않은 인용은 제외한다"고 적혀 있습니다. 그런데 지금 코드는 빼지 않고 `verified=false`로 보여 줍니다. 12월 1일 김태후가 바꿨고(7f6d8c6, #163), 같은 날 본인 커밋(b6b3c2f)에서 같은 코드를 다시 반영했습니다. 처음 "제외"로 만든 사람으로서 이 변경을 어떻게 판단했나요? 바뀐 뒤에는 서류 분석 결과에서 사용자가 검증되지 않은 근거를 어떻게 알아보고, 그 근거 때문에 잘못 판단할 위험은 어떻게 다루나요? (근거: `logs/daily/2026-11-24-김민건.md` 8행, `backend/app/services/documents.py` 311~331행과 375~383행, 커밋 7b1fb16·7f6d8c6·b6b3c2f, `logs/daily/2026-12-01-김태후.md` 27-29행) | - 11-24 PR #152에서는 2차 실패 인용을 제외했으나, CLAUDE.md·API.md 기준(채팅·서류 동일하게 빼지 않고 '원문 확인 필요' 표시)에 맞춰 김태후가 7f6d8c6(#163)에서 수정했고, 당일 본인 통합 커밋(b6b3c2f)에서 문서 기준으로 맞는 변경이라 판단해 그대로 반영함<br>- 실패 인용에 verified=false와 주황색 '원문 확인 필요' 배지를 표시하고, 결과 상단 notice·confidence=low·needs_expert(1345 상담 안내) 동시 노출로 오판 방지 | logs/daily/2026-11-24-김민건.md 8행, CLAUDE.md 도메인 핵심, docs/API.md 1절, documents.py 374-386행, Result.tsx 11-25행, test_us04_us05_analysis.py 232-255행 (7f6d8c6·b6b3c2f) | 네 |
| 2 | 요청 제한은 `X-Client-Id`가 8~64자일 때 그 값을 키로 씁니다. 이 ID는 브라우저가 스스로 만들어 보내는 값입니다. 요청마다 새 ID를 보내는 사람이 있으면 이 제한은 LLM 호출 비용을 어디까지 막을 수 있다고 보나요? ID 대신 IP를 쓰지 않은 이유는 무엇인가요? (근거: `backend/app/core/rate_limit.py` 20~25행(`_client_key`)과 48~54행, 커밋 e282830) | - rate_limit.py는 X-Client-Id(8~64자) 기준, 미전달 시 IP 기준으로 분당 요청(chat 30·documents 10·search 60)을 제한함<br>- 요청마다 새 UUID 생성 시 우회 가능해 코드만으로 악성 비용 폭증은 못 막음<br>- 발표장 공용 와이파이 동일 IP 차단 방지를 위해 IP 단독 제한을 쓰지 않았고, 실제 비용 상한은 OpenAI 계정 한도로 방어 | backend/app/core/rate_limit.py 20-25·48-55행, config.py 61-63행, RUNBOOK.md 8절 요청 제한, ai-check-log.md 2026-12-03 요청 제한 우회 (e282830) | 네 |
| 3 | 브라우저 마스킹 정규식 위에 "Keep these number formats in sync with backend/app/common/identity_patterns.py"라는 주석이 있습니다. 두 언어로 따로 적은 패턴이 어긋나면 어떤 일이 생기나요? 서버가 저장과 LLM 전송 전에 다시 가리기는 합니다. 하지만 서버만 잡는 형식이 있으면, 그 번호는 서버로 가는 요청에는 가려지지 않은 채 실립니다. 두 패턴이 같다는 것을 지금 어떤 테스트나 절차로 확인하고 있나요? (근거: `frontend/src/documents/prepareUpload.ts` 9~15행(`maskIdentifiers`)과 106행, `backend/app/common/identity_patterns.py` 21-23행, `backend/app/services/documents.py` 150행, `logs/daily/2026-11-17-김민건.md` 9·13·20행, 커밋 b787b5b·2dd3574) | - prepareUpload.ts와 identity_patterns.py에 정규식 3종을 별도 유지해 한쪽만 변경 시 서버만 잡는 번호가 브라우저 전송 JSON에는 가려지지 않은 채 실릴 위험 존재(서버 저장·LLM 전송 전 재마스킹과 별개)<br>- 현재 각 파일 단위 테스트(Vitest·pytest)와 주석으로만 맞춰둔 상태이며, 두 파일 정규식 동일성 자동 대조 테스트는 없음 | frontend/src/documents/prepareUpload.ts 9-15·106행, backend/app/common/identity_patterns.py 21-23행, documents.py 150행, prepareUpload.test.ts 5-22행, test_documents_api.py 115-122행 | 못 하겠음 |
| 4 | 방금 본 화면이 어느 파일에서 처리되나요? | - 업로드 화면: frontend/src/screens/Upload.tsx<br>- 브라우저 텍스트 추출·번호 마스킹: frontend/src/documents/prepareUpload.ts<br>- 분석 결과·형광펜·체크리스트: frontend/src/screens/Result.tsx / 질문 채팅·스트리밍: frontend/src/screens/Chat.tsx | frontend/src/screens/Upload.tsx, prepareUpload.ts 92-113행, Result.tsx 66-170행, Chat.tsx, App.tsx 14-32행 | 네 |
| 5 | 본인이 쓴 테스트 하나가 어떤 잘못된 구현을 잡아내나요? | - 프론트(prepareUpload.test.ts): 번호 3종 마스킹 누락 또는 10MB 초과·미지원 확장자(.txt) 통과 시 413·415 미반환 결함 검출<br>- 백엔드(test_streaming_and_security.py 격리 테스트): 타 X-Client-Id의 후속 질문 조회·해결 404 미차단 및 분석 삭제 시 open_questions 잔존 결함 검출 | frontend/src/documents/prepareUpload.test.ts 5-34행, backend/tests/test_streaming_and_security.py 178-236행 (alembic 0003 ON DELETE CASCADE) | 네 |

### 김태후 (bbanana502)

| # | 질문 | 내 답 | 근거 | 자신 있나 |
| --- | --- | --- | --- | --- |
| 1 | `submit_answers`에서 자유 입력 답변을 마스킹하는 위치를 "LLM에 보내기 직전"이 아니라 "저장하기 전"으로, 그것도 필수 답변 확인 뒤로 잡았습니다. 그래서 번호만 적은 답도 "답함"으로 처리되고, 이미 DB에 있던 답변은 다시 시도할 때만 가려집니다. 이 위치에서 생기는 이런 결과들을 어떻게 따져 보고 이 위치로 정했나요? (근거: `backend/app/services/documents.py` 210행(커밋 011b582), `backend/tests/test_answers_masking_us03.py` 76-105행(커밋 963b41c), `logs/daily/2026-11-24-김태후.md` 13-15행·28행·31-32행) | 서류 본문과 같은 기준("추출 직후 마스킹, 값은 저장하지 않음")을 따르려고 저장 전으로 정했습니다. 그래서 상세 응답·재시도에도 원래 번호가 다시 나오지 않습니다. 대신 번호만 적은 답이 "답함"이 되고, 이미 저장된 옛 답변은 재시도 때만 가려지는 건 알고도 두었고 리뷰 확인은 못 받았습니다. | `backend/app/services/documents.py` 199~210행(필수 확인 → `mask()` → 저장), `backend/tests/test_answers_masking_us03.py` 76~105행, `logs/daily/2026-11-24-김태후.md` "아직 설명하지 못하는 것" 1·2 | 애매함 |
| 2 | 서류 분석 인용을 고치면서 팀원이 쓴 테스트 2곳의 기대값을 "실패한 인용은 빠진다"에서 "원문 확인 필요로 보여 준다"로 바꿨습니다. 팀 규칙은 "테스트 기대값을 구현에 맞춰 바꾸지 않는다"입니다. 이번 변경이 이 규칙에 걸리지 않는다고 본 이유는 무엇이고, 테스트를 고칠지 문서를 고칠지는 어떤 기준으로 갈랐나요? 그리고 가짜 LLM으로만 확인했는데, 실제 재생성 뒤에 실패한 인용이 어떻게 보일지는 어떻게 설명하나요? (근거: 커밋 1705319(`backend/tests/test_us04_us05_analysis.py`, `backend/tests/test_translation.py`), `backend/app/services/documents.py` 375-383행(커밋 7f6d8c6), `logs/daily/2026-12-01-김태후.md` 27-29행·45행, `CLAUDE.md` 팀 규칙) | CLAUDE.md와 API.md가 "그래도 실패하면 원문 확인 필요로 표시"라고 정해 두었고, 두 테스트의 "실패 인용은 빠진다"는 그 문서와 반대였습니다. 그래서 구현에 맞춘 게 아니라 문서 기준으로 기대값을 고쳤고, 테스트를 먼저 바꿔 실패하는 걸 본 뒤 구현을 고쳤습니다. 다만 김민건·이주환에게 미리 묻지 않았고, 실제 LLM 재생성 뒤 화면 표시는 확인하지 못했습니다. | 커밋 1705319(테스트 먼저)·7f6d8c6(구현), `backend/app/services/documents.py` 374~386행 `cite()`, `logs/daily/2026-12-01-김태후.md`(바꾼 테스트 2개 실패 → 204 passed, "가짜 LLM으로만 확인"), CLAUDE.md 도메인 핵심, API.md 1절 | 애매함 (실제 LLM 부분은 못 하겠음) |
| 3 | 분석 시간 제한을 90초에서 180초로 바꾸면서, 테스트를 "기본값이 180.0인지 확인"과 "제한을 2초로 줄여 시간 초과 시 failed가 되는지 확인" 두 개로 나눴습니다. 이 두 테스트가 실제 배포 환경의 180초 동작에 대해 무엇을 보장하고 무엇을 보장하지 못하나요? 또 배포 주소에서 한 번 잰 약 87초(전체 115초)만으로 첫 분석과 인용 재생성이 함께 쓸 시간을 180초로 정한 근거는 무엇인가요? (근거: `backend/tests/test_us04_us05_analysis.py` 190-209행(커밋 33aa9b7), `backend/app/core/config.py` 19행(커밋 a6ae9f5), `logs/daily/2026-12-02-김태후.md` 26행·40행, `docs/requirements/backlog.md` 머리말 수정 이력(2026-12-02)) | 두 테스트는 기본값이 backlog 값 180인지와, 시간을 넘기면 failed가 되는 동작만 보장합니다. 배포 서버에 180이 실제로 들어갔는지, 재생성 도중에 시간이 다 되는 경우는 보장하지 못합니다. 180초는 한 번 잰 87초에 재생성 한 번을 더한 정도로 잡은 값이고, 여러 번 재서 정한 근거는 없습니다. | `backend/tests/test_us04_us05_analysis.py` 192~209행, `backend/app/core/config.py` 19행, `logs/daily/2026-12-02-김태후.md`(115초·87초 1회 측정), backlog 머리말 2026-12-02 수정 | 애매함 |
| 4 | 방금 본 화면이 어느 파일에서 처리되나요? | 조문 화면은 `Provision.tsx`가 그리고, `api/provisions.ts`가 `/provisions`와 `/provisions/related`를 부릅니다. 서버는 `api/v1/provisions.py`의 `get_provision`·`related`이고, 없는 조문이면 둘 다 404를 주고 화면은 "조문을 찾을 수 없어요"를 띄웁니다(#175). | `frontend/src/screens/Provision.tsx` 21·28행, `frontend/src/api/provisions.ts` 5·9행, `backend/app/api/v1/provisions.py` 53·56·98·101행, `frontend/src/i18n.ts` `provision.notFound` | 네 |
| 5 | 본인이 쓴 테스트 하나가 어떤 잘못된 구현을 잡아내나요? | `test_answers_masking_us03.py`는 `submit_answers`에서 자유 입력 답변에 `mask()`를 빼먹은 구현을 잡습니다. 11-24 고치기 전에 2개가 실패했고, 12-07 현재 코드에서 그 마스킹 줄을 일부러 지웠을 때도 2개 모두 실패했습니다. | `backend/tests/test_answers_masking_us03.py` 76·96행, `logs/daily/2026-11-24-김태후.md`(수정 전 2 failed), `logs/daily/2026-12-07-김태후.md` 일부러 틀린 구현 시험 표 | 네 |

### 여철준 (justhumannn)

| # | 질문 | 내 답 | 근거 | 자신 있나 |
| --- | --- | --- | --- | --- |
| 1 | 서버가 켜져 있는 동안 자동 동기화가 새 판 법령을 다시 적재합니다. 이미 `review`·`done` 상태인 분석 건의 `result`에는 옛 판 기준 `provision_id`·`quote_ko`가 저장돼 있고, 같은 시각에 스트리밍 중인 질문도 있을 수 있습니다. 재적재 전후로 이 데이터들의 근거 표시와 검증 결과는 각각 어떻게 됩니까? 일일 기록에 "자동 반영된 새 판을 사람이 언제 검토할지"가 미정이라고 적혀 있는데, 이 상태에서 사람 검토 없이 새 판을 바로 답변 근거로 쓰게 둔 이유는 무엇입니까? (근거: `backend/app/services/law_sync.py` 1-10행, 87-104행; `logs/daily/2026-11-17-여철준.md` 11행, 34행) | | | |
| 2 | 처음 넣은 90초 제한(37bb215)은 `run_analysis` 한 번만 감쌌습니다. 지금은 재생성이 생기면서 `asyncio.timeout` 하나가 첫 분석과 인용 재생성을 함께 감쌉니다(김민건 d10570f). 배포 환경에서 AI 분석 단계가 약 87초 걸렸다면, 재생성까지 가는 경우에 사용자가 받는 결과는 "원문 확인 필요"와 `failed` 중 어느 쪽이 되기 쉽고, 그렇게 판단한 근거는 무엇입니까? 시간 초과 테스트는 제한을 2초로 줄이고 `run_analysis`를 멈춰 두는 방식인데, 이 테스트가 "재생성 도중 시간이 다 된 경우"까지 확인한다고 말할 수 있습니까? 그렇지 않다면 무엇이 빠져 있습니까? (근거: `backend/app/services/documents.py` 284-290행, 312-331행; `backend/tests/test_us04_us05_analysis.py` 199-210행(본인 aa88ee0 이후 33aa9b7에서 변경); 커밋 37bb215, d10570f; `logs/daily/2026-12-02-김태후.md` 40행) | | | |
| 3 | `test_us04_unverifiable_citation_is_not_shown_as_verified`는 결과에 남은 인용 중 가짜 인용이 있을 때만 `verified is False`를 확인합니다. 가짜 인용이 결과에서 아예 빠져도 이 테스트가 통과하는 이유는 무엇입니까? 테스트를 쓴 11-23 당시 코드는 실패한 인용을 결과에서 뺐고, 지금은 `verified=false`로 남깁니다. 그 변화 전후로 이 테스트가 확인하는 것은 무엇이 달라졌습니까? 일일 기록에는 테스트 코드를 Claude가 쓴 그대로 사용했다고 되어 있는데, 각 테스트가 인수 조건을 실제로 확인하는지는 어떤 방법으로 직접 확인했습니까? (근거: `backend/tests/test_us04_us05_analysis.py` 214-227행, 232-255행; 커밋 aa88ee0(#139); `backend/app/services/documents.py` 375행; `logs/daily/2026-11-23-여철준.md` 14·15·25행) | | | |
| 4 | 방금 본 화면이 어느 파일에서 처리되나요? | | | |
| 5 | 본인이 쓴 테스트 하나가 어떤 잘못된 구현을 잡아내나요? | | | |

### 이주환 (jhlarry1109)

| # | 질문 | 내 답 | 근거 | 자신 있나 |
| --- | --- | --- | --- | --- |
| 1 | 인용의 `verified`는 한국어 원문과 맞는지만 확인합니다. 그 뒤 Azure NMT가 `category=general`로 베트남어 번역을 만듭니다. 베트남어만 읽는 결혼이민자가 기한, 금액, 부정·예외 표현이 틀린 번역을 받는다면, 지금 구조에서 그 오류는 어느 단계에서 드러나고 누가 책임을 집니까? 법률 전용이 아닌 `general` 카테고리를 고른 기준도 설명해 주세요. (근거: `backend/app/translation.py` 57-120행(특히 90-91행), `backend/app/services/qa.py` 192-203행, `logs/daily/2026-11-17-이주환.md` 33행) | 무료로 쓰려고 Azure 표준 번역의 기본값 `general`을 썼고, `verified`는 한국어 원문만 봐서 번역이 틀려도 서비스 안에서는 드러나지 않습니다. 화면에 '기계번역·참고용'을 붙였지만 품질 확인은 우리 몫이고, 원문과 대조한 평가는 아직 없습니다. | `backend/app/translation.py` 87~117행, `frontend/src/components/LegalTranslation.tsx` | |
| 2 | 인용 번역 캐시는 프로세스 메모리 안의 `OrderedDict`이고 최대 1,024개입니다. 서버를 재시작하거나 워커가 여러 개면 캐시가 비거나 따로 쌓입니다. 기록에는 사용량과 비용을 재지 않았고, 한도에 닿으면 Azure가 멈추고 앱은 `unavailable`로 처리하는 설계라고 되어 있습니다. 시연과 배포에서 F0 한도(월 200만 자)에 닿을 수 있는지는 어떻게 판단했습니까? 한도를 넘긴 뒤 캐시에 있는 인용과 없는 인용은 베트남어 화면에서 각각 어떻게 보입니까? (근거: `backend/app/translation.py` 25-26행, 79-83행, 108-112행, 113-116행; `docs/decisions/law-translation-2026-11-17.md` 18행, 31행; `logs/daily/2026-11-17-이주환.md` 22행·34행) | 검증된 인용만 번역해서 시연 정도로는 안 넘는다고 봤지만, 실제 사용량은 재 보지 않았습니다. 넘으면 캐시에 있던 인용은 번역이 그대로 보이고, 없는 인용은 '번역을 불러오지 못했습니다' 안내가 뜹니다. | `backend/app/translation.py` 24~26·108~120행, `frontend/src/components/LegalTranslation.tsx` | |
| 3 | `_in_force_version`은 최신 판이 아직 시행 전이면 최근 커밋 30개(이전 판 최대 29개)를 거슬러 현행 판을 찾습니다. 못 찾으면 경고만 남기고 시행 전인 최신 판을 적재합니다(57c82cc). 반면 커밋 조회가 HTTP 오류면 `fetch`가 그 법령을 통째로 건너뜁니다(본인 50618c2). 오류 처리를 추가할 때 "못 찾음"과 "HTTP 오류"를 다르게 둔 것은 어떻게 판단했습니까? 시행 전 판으로 적재된 조문(`status = "not_yet"`)은 현행성 계산, 인용 검증의 "현행" 판단, 조문 화면 표시에서 각각 어떻게 다뤄집니까? (근거: `backend/ingest/sources/legalize_kr.py` 38-54행, 62-74행; `backend/ingest/loader.py` 68-71행; `backend/tests/test_legalize_kr.py` 9-55행) | '못 찾으면 최신 판'은 원래 코드(57c82cc)이고, 제가 50618c2에서 넣은 건 HTTP 오류면 기존 원문을 두고 그 법령을 건너뛰는 처리라 '못 찾음' 쪽은 손대지 않았습니다. 시행 전 판 조문은 `not_yet`이라 검색에서 빠지고, 인용 검증도 실패하고, 조문 화면에는 '현행 아님'으로 나옵니다. | `backend/ingest/sources/legalize_kr.py` 38~79행, `backend/app/generation/verify.py`, `frontend/src/screens/Provision.tsx` | |
| 4 | 방금 본 화면이 어느 파일에서 처리되나요? | 질문 화면은 `Chat.tsx`, 근거 카드는 `CitationCard.tsx`, '조문 보기'는 `Provision.tsx`이고, 서버는 `api/v1/chat.py`·`provisions.py`입니다. | `frontend/src/screens/Chat.tsx`, `frontend/src/components/CitationCard.tsx`, `frontend/src/screens/Provision.tsx` | |
| 5 | 본인이 쓴 테스트 하나가 어떤 잘못된 구현을 잡아내나요? | `test_legalize_kr.py`는 시행령 수집이 실패했을 때 기존 원문을 덮어쓰거나 다음 법령 수집까지 멈추는 구현을 잡습니다. 500·시간 초과·503·502 네 경우를 다 돌립니다. | `backend/tests/test_legalize_kr.py` 9~55행 | |

## 질문 전제 수정 기록

받은 질문을 코드·문서·`git log`와 대조해, 사실과 다른 전제와 행 번호만 고쳤다. 질문이 짚는 약점은 그대로 두었다.

| 질문 | 고친 것 |
| --- | --- |
| 팀 8·12, 김태후 3 | 행 번호 |
| 팀 9 | 테스트는 404만이 아니라 ID 없음·짧음 400도 확인함 |
| 팀 10 | 삭제 뒤 목록에서 빠지는지도 확인함, 행 번호 |
| 팀 13 | '못 한 것'에 사용자 평가도 있음, 180초는 환경변수로도 반영 가능, 요청 제한은 대본 질의응답 대비에 있음 |
| 권길현 1 | 표시만 지우는 분기는 앞 단계(`alignment_errors` → 재생성 → 근거 확인 실패 안내) 때문에 실제로 타지 않음 |
| 권길현 2 | 인용 4개·5줄은 같은 시기가 아니라 일주일 뒤(addfa40), 밀려나는 건 검색 조문만이 아니라 선택된 조 전체 |
| 김민건 1 | `verified=false`로 바꾼 사람은 김태후(7f6d8c6), 김민건 b6b3c2f는 다시 반영 |
| 김민건 3 | 주석 원문(영어), 서버가 다시 가린다는 사실 |
| 여철준 2 | 첫 분석과 재생성을 함께 감싼 커밋은 김민건 d10570f, 37bb215는 한 번만 감쌌음 |
| 여철준 3 | US-04 인용 검증 조건은 여철준이 체크하지 않음(김태후 c7aec6a) |
| 이주환 2 | "한도를 넘지 않는다"고 판단한 기록은 없음, 캐시에 있는 인용은 한도 뒤에도 번역됨 |
| 이주환 3 | "못 찾으면 최신 판" 로직은 권길현 57c82cc, 이주환은 HTTP 오류 처리(50618c2) |

## 3. 못 답한 것 분류

| 질문 | 분류 | 처리 |
| --- | --- | --- |
| | 지금 찾으면 됨 / 보완 가능 / 못 고침 | |

## 4. 발표에서 먼저 말할 것

(위에서 '못 고침'으로 분류한 것)
-
