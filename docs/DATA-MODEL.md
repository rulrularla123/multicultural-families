# 데이터 구조

- 작성일: 2026-11-09
- DB: PostgreSQL 16+ + pgvector, 문자 인코딩 UTF-8. 스키마 변경은 Alembic 마이그레이션으로만 한다.
- 근거: [PRD 6·7절](PRD.md), [백로그](requirements/backlog.md)

## 1. 법령

| 모델 (테이블) | 필드 | 설명 | 기능 |
| --- | --- | --- | --- |
| LegalDocument (`legal_documents`) | `id` TEXT PK | 법령 ID. 법제처 법령 ID 또는 `출입국관리법` 같은 고유 이름 | F-08 |
| | `doc_type` TEXT | `law`(법률) · `decree`(시행령) · `rule`(시행규칙) · `guide`(안내 매뉴얼) | F-02, F-08 |
| | `title_ko` TEXT, `title_vi` TEXT NULL | 법령명, 베트남어 법령명 | F-02 |
| | `issuer` TEXT NULL, `issued_date` DATE NULL | 소관 부처, 공포일 | F-02 |
| | `effective_from` DATE NULL, `effective_to` DATE NULL | 시행일, 폐지일. 현행 여부는 `status`와 오늘 기준 시행·폐지일을 함께 검사 | F-01, F-02 |
| | `status` TEXT | 법령 상태 (`in_force` 등). 현행성 검사에 사용 | F-01, F-02 |
| | `reviewed` BOOL, `reviewed_by` TEXT NULL, `reviewed_at` TIMESTAMPTZ NULL, `review_note` TEXT NULL | 법령 데이터 자체의 사람 검토 기록. 이용자 답변 승인 단계가 아님 | F-08 |
| | `source_url` TEXT NULL, `raw_hash` TEXT NULL | 원문 출처, 원문 해시(같은 내용 재적재 감지) | F-08 |
| | `is_sample` BOOL | 테스트용 샘플 법령. 검색에서 뺀다 | F-08 |
| | `law_mst` TEXT NULL, `law_id` TEXT NULL, `promulgation_no` TEXT NULL | 적재한 판의 법령일련번호(판마다 다름), 법령ID(판이 바뀌어도 같음), 공포번호. legalize-kr 머리말에서 읽는다 (0002) | F-02, F-08 |
| | `loaded_at` TIMESTAMPTZ NULL | 이 판을 DB에 적재한 시각 | F-08 |
| | `version_status` TEXT | 최신 판 확인 결과 `current`(최신) · `upcoming`(최신, 시행 예정 개정 있음) · `outdated`(새 판이 시행 중) · `unknown`(확인 못 함). 새 판을 적재하면 `unknown`으로 돌아간다 | F-01, F-02, F-08 |
| | `version_checked_at` TIMESTAMPTZ NULL, `version_checked_source` TEXT NULL | 마지막 확인 시각, 비교한 곳(`law.go.kr` · `legalize-kr`) | F-08 |
| | `needs_reindex` BOOL | 동기화로 새 판을 적재했지만 쉬운 요약·임베딩을 아직 못 만든 법령. 다음 동기화에서 채운다 | F-08 |
| | `latest_mst` TEXT NULL, `upcoming_mst` TEXT NULL, `upcoming_effective_from` DATE NULL | 확인 당시 시행 중인 판, 공포됐지만 시행 전인 판과 그 시행일 | F-02 |
| DocumentRelation (`document_relations`) | `src_doc`, `dst_doc`, `rel` (PK) | 법령 사이 관계: `GUIDES`(시행령·시행규칙 → 상위 법률), `AMENDS`, `REPLACES` | F-02 |
| Provision (`provisions`) | `id` TEXT PK | 조문 노드 ID. 예: `출입국관리법:J25:H1` (제25조 제1항) | F-01, F-02 |
| | `document_id` FK, `parent_id` TEXT NULL, `jo_id` TEXT | 소속 법령, 상위 노드, 소속 조 | F-02 |
| | `level` TEXT | `pyeon`(편) · `jang`(장) · `jeol`(절) · `gwan`(관) · `jo`(조) · `hang`(항) · `ho`(호) · `mok`(목) | F-02 |
| | `number` TEXT, `heading` TEXT NULL | 번호(제25조의2 같은 가지번호 포함), 조 제목 | F-02 |
| | `text_ko` TEXT, `full_text_ko` TEXT | 노드 자신의 본문, 하위 항·호를 포함한 전체 | F-01, F-02 |
| | `path` TEXT, `ordinal` INT | 표시 경로(제3장 > 제25조), 순서 | F-02 |
| | `effective_from`, `effective_to` DATE NULL | 조문 단위 시행·폐지일 | F-01 |
| Chunk (`chunks`) | `id` PK, `provision_id` FK, `jo_id`, `document_id` | 검색 단위 | F-01 |
| | `kind` TEXT, `lang` TEXT | `original`(한국어 원문) · `summary`(한국어 쉬운 요약) · `azure_translated_summary`(NMT로 번역한 베트남어 요약). 기존 `summary`·`vi`는 표시·검색·신규 임베딩에서 제외한다 | F-01 |
| | `content` TEXT, `tokens` TEXT NULL | 내용, 한국어 토큰화 결과 | F-01 |
| | `tsv` TSVECTOR (계산 열) | 전문 검색 | F-01 |
| | `embedding` VECTOR(1536) NULL | 임베딩 | F-01 |
| ProvisionEdge (`provision_edges`) | `src_id`, `dst_id`, `rel` (PK) | 조문 사이 관계: `REFERENCES`(참조), `GUIDES`(시행령·규칙 → 법률), `AMENDS`, `REPLACES`, `REPEALS`. 현재 수집기의 주 관계는 REFERENCES·GUIDES | F-01, F-02 |
| | `evidence` TEXT, `method` TEXT, `confidence` FLOAT | 근거 문구, `rule`·`llm`·`manual`, 확신도 | F-02 |
| UnresolvedReference (`unresolved_references`) | `src_id`, `evidence`, `reason` | 해석하지 못한 참조. 대상 법령을 추가 적재할 때 본다 | F-08 |

## 2. 서류 분석 건 (핵심 대상)

`analyses` 등 아래 테이블의 생성 기준은 `backend/alembic/versions/0001_init.py`다. 서류 분석 서비스는 비동기 SQL로 이 테이블을 사용하며 별도의 `Analysis` ORM 클래스가 있다는 뜻은 아니다.

| 모델 (테이블) | 필드 | 설명 | 기능 |
| --- | --- | --- | --- |
| 서류 분석 건 (`analyses`) | `id` UUID PK | 분석 건 ID | F-03~F-07 |
| | `client_id` TEXT, 인덱스 | 브라우저 익명 ID. 다른 ID의 건은 보이지 않는다 | F-07 |
| | `created_at`, `updated_at` TIMESTAMPTZ | 올린 일시, 바뀐 일시 | F-07 |
| | `lang` TEXT | 결과 언어 `vi` · `ko` | F-09 |
| | `filename`, `mime` TEXT, `file_size` INT, `page_count` INT NULL | 파일 형식·크기·쪽 수와 형식별 기본 파일명. 원본 파일과 파일명은 받지 않는다 | F-03 |
| | `text` TEXT | 마스킹한 추출 텍스트. 쪽 경계는 폼피드(`\f`) | F-03, F-05 |
| | `masked_count` INT | 마스킹한 식별정보 개수 (값은 저장하지 않음) | F-03 |
| | `status` TEXT | 아래 상태값 | 전체 |
| | `stage` TEXT NULL | 분석중 세부 단계 (추출·검색·분석·검증) | F-05 |
| | `job_id` TEXT NULL | 현재 분석 작업 ID. 취소·재시도 뒤 늦게 온 결과를 버리는 데 쓴다 | F-05, F-07 |
| | `intake` JSONB NULL | 서류 종류, 한 줄 요약, 개인 상황 질문 목록 | F-04 |
| | `facts` JSONB NULL | 추출한 상황 사실·확인 데이터. 상세 응답에 포함, 별도 수정 API 없음 | F-04 |
| | `answers` JSONB NULL | 질문 답변 | F-04 |
| | `result` JSONB NULL | 분석 결과 (요약, 조항 분류, 주의점, 다음 행동, 추가 질문, 확신도, 전문가 상담 필요) | F-05 |
| | `checklist` JSONB NULL | 다음 행동별 체크 여부 `[{index, done}]` | F-06 |
| | `error` TEXT NULL | 분석 실패 이유 (사용자에게 보여 줄 문구) | F-05 |
| UsageLog (`usage_log`) | `id`, `created_at`, `kind`, `ref`, `model_breakdown`, `input_tokens`, `output_tokens`, `cost_usd` | LLM 사용량 기록 (비용 확인용) | 전체 |
| OpenQuestion (`open_questions`) | `id` INT PK, `created_at` TIMESTAMPTZ, `client_id` TEXT NULL (0003), `session_id` TEXT NULL, `analysis_id` UUID NULL FK `ON DELETE CASCADE` (0003), `source` TEXT (`chat`·`analysis`), `question` TEXT, `resolved` BOOL, `resolved_at` TIMESTAMPTZ NULL | 후속 미해결 질문 추적. 작성자의 익명 ID(`client_id`)로 조회·해결을 격리하고 분석 삭제 시 함께 지워진다 | F-01, F-05, F-07 |

### 상태값 (`analyses.status`)

| 상태값 | 화면 표시 | 누가 바꾸나 | 언제 |
| --- | --- | --- | --- |
| `uploaded` | 업로드됨 | 서버 | 브라우저에서 추출·마스킹한 텍스트를 받아 서버에서 다시 마스킹함 |
| `questions` | 질문 대기 | 서버 | 서류 종류·요약·개인화 질문 생성 완료 |
| `analyzing` | 분석중 | 사용자 요청 → 서버 | 필수 질문에 모두 답하고 분석 시작 |
| `failed` | 분석 실패 | 서버 | LLM 오류·시간 초과·형식 오류. 다시 시도하면 `analyzing` |
| `review` | 결과 확인 | 서버 | 분석 결과 저장 (인용 검증 포함) |
| `done` | 완료 | 사용자 | 체크리스트를 모두 체크. 하나라도 풀면 `review` |
| `canceled` | 취소됨 | 사용자 | `uploaded`·`questions`·`analyzing`·`review`에서 취소. 끝 상태 |

- 분석 결과를 저장할 때 `job_id`가 지금 작업과 같고 상태가 `analyzing`일 때만 저장한다. 취소·재시도 뒤 도착한 결과는 버린다.
- `failed`·`done`·`canceled`에서는 취소할 수 없고(409), `done`·`canceled`에서는 분석 시작·재시도가 거절된다(409). 삭제는 언제든 된다.
- 서버가 재시작되면 실행 중이던 `analyzing` 건은 `failed`(재시도 안내 문구)로, 미완료 `uploaded` 건은 `canceled`로 자동 복구된다.

## 3. LLM에 보내지 않는 정보

| 데이터 | 이유 |
| --- | --- |
| 식별정보 패턴(외국인등록번호, 주민등록번호, 여권번호, 휴대전화번호) | 브라우저에서 추출 직후 마스킹하고, 서버에서도 다시 가린 뒤 저장하고 LLM에 보낸다 |
| 원본 파일 | 저장하지도 보내지도 않는다 |
| `client_id`, 분석 건 ID, `job_id` | 분석에 필요 없다 |

## 4. 시드·샘플 데이터

| 데이터 | 용도 |
| --- | --- |
| 샘플 법령 (`is_sample=true`) | 현재 저장소에 없다. `backend/data/laws/` 아래 `_`로 시작하는 폴더를 두고 `python -m ingest load --samples`로 적재하면 샘플로 표시되고 검색에서 빠진다 (`ingest/loader.py`) |
| 시연용 서류 1건 (`backend/data/demo/demo-extension-supplement-notice.docx`) | 데모 때 직접 업로드. 가상 문서이며 마스킹 시연용 가짜 번호만 들어 있다. 사이트에서 기본 제공하는 샘플은 없다 |
