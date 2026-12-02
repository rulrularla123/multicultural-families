from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://legal:legal@localhost:5433/legal"

    openai_api_key: str = ""
    # 공개 법령 인용·한국어 요약의 번역 전용. 브라우저로 전달하지 않는다.
    azure_translator_key: str = ""  # Azure에서 F0 단일 서비스 리소스를 생성한다
    azure_translator_region: str = ""  # global 리소스는 생략, regional 리소스는 해당 리전
    translation_timeout_seconds: float = 10.0
    # 서류 분석 LLM 호출(첫 분석 + 인용 재생성)이 이보다 오래 걸리면 분석 실패로 처리한다 (백로그 US-04 설계값).
    # 2026-12-02 90초 → 180초: 배포 주소에서 실제 AI 분석 단계가 약 87초 걸렸다
    analysis_timeout_seconds: float = 180.0
    chat_timeout_seconds: float = 90.0
    intake_timeout_seconds: float = 45.0
    # 모델명은 환경변수로 교체한다. fast 모델은 질의 재작성·조문 요약에 사용.
    openai_chat_model: str = "gpt-5"
    openai_fast_model: str = "gpt-5-mini"
    openai_embedding_model: str = "text-embedding-3-large"
    # GPT-5 계열 추론 강도 (minimal | low | medium | high). 응답 속도와 품질의 균형
    # 챗봇 답변. minimal은 빠르지만 "법 제n조"·"영 제n조" 같은 교차 참조를 잘못 읽는 경우가 있어 low를 쓴다
    openai_reasoning_effort: str = "low"
    openai_analysis_reasoning_effort: str = "minimal"  # 문서 분석
    openai_fast_reasoning_effort: str = "minimal"
    # pgvector HNSW 인덱스는 vector 타입 기준 2,000차원까지라 1536으로 줄여 쓴다.
    # 바꾸면 alembic 마이그레이션의 vector(1536)도 같이 바꿔야 한다.
    embedding_dim: int = 1536

    reranker: Literal["none", "cross-encoder"] = "none"
    reranker_model: str = "BAAI/bge-reranker-v2-m3"

    retrieval_k: int = 50        # BM25 / 벡터 각각 가져올 후보 수
    context_k: int = 10          # LLM에 넘길 최종 조문 수
    graph_hops: int = 2
    graph_frontier: int = 20     # hop마다 확장할 최대 노드 수

    # 개발용: OpenAI 대신 app.llm_fake의 고정 응답을 쓴다. 시연·운영에서는 반드시 false
    llm_fake: bool = False

    # true면 '_' 샘플(테스트) 법령도 검색한다. 개발 초기 확인용
    include_samples: bool = False

    # 국가법령정보센터 Open API 인증값(OC). 있으면 `python -m ingest versions`가 법제처 공식 현행 판과 비교한다.
    # 없으면 legalize-kr과 비교한다
    law_go_kr_oc: str = ""
    github_token: str = ""
    # 최신 판 확인이 이보다 오래됐으면 답변·조문 화면에 "최신 판 확인 필요"를 표시한다
    law_version_max_age_days: int = 7
    # 서버가 켜져 있는 동안 이 주기(시간)마다 최신 판을 확인하고, 새 판이 시행 중인 법령만 다시 받아 요약·임베딩한다.
    # 0이면 자동 동기화를 끈다 (테스트는 0)
    law_sync_interval_hours: float = 24

    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    # 분당 요청 제한 (0 이하이면 끔). 공개 데모 시 OpenAI/Azure 과다 호출 방지
    rate_limit_chat_per_min: int = 30
    rate_limit_documents_per_min: int = 10
    rate_limit_search_per_min: int = 60

    # 운영/사용량 조회용 관리자 키 (/api/v1/usage/summary). 비어 있으면 403으로 막는다
    admin_api_key: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
