"""스트리밍 delta 증분 전송, X-Client-Id 격리, /search 마스킹, /usage 보호, 요청 속도 제한 테스트."""

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import text

from app import llm
from app.api.v1 import questions as questions_api
from app.api.v1 import search as search_api
from app.core import rate_limit
from app.core.config import Settings, get_settings
from app.core.db import SessionLocal, engine, get_session
from app.documents.extract import DOCX
from app.generation.answer import LegalAnswer
from app.main import app
from app.retrieval.rewrite import RewrittenQuery
from app.schemas.chat import ChatRequest
from tests.document_payload import document_payload

CID_A = "sec-client-aaaa-01"
CID_B = "sec-client-bbbb-02"


def test_parse_stream_emits_incremental_deltas_without_duplication(monkeypatch):
    """US-01: 실시간 LLM 스트리밍에서 on_text는 누적 전체가 아니라 새로 추가된 delta만 넘긴다."""
    payload = {
        "answer": "체류기간 연장허가는 체류기간이 끝나기 전에 신청해야 합니다 [1].",
        "citations": [{"marker": 1, "provision_id": "출입국관리법:J25", "quote_ko": "체류기간이 끝나기 전에"}],
        "confidence": "high",
        "needs_expert": False,
        "follow_up_questions": [],
    }
    raw_json = json.dumps(payload, ensure_ascii=False)
    chunks = [raw_json[i : i + 7] for i in range(0, len(raw_json), 7)]
    parsed = LegalAnswer.model_validate(payload)

    class FakeStream:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        def __aiter__(self):
            async def gen():
                for c in chunks:
                    yield SimpleNamespace(type="response.output_text.delta", delta=c)

            return gen()

        async def get_final_response(self):
            return SimpleNamespace(output_parsed=parsed, usage=None)

    fake_client = SimpleNamespace(responses=SimpleNamespace(stream=lambda **kw: FakeStream()))
    monkeypatch.setattr(llm, "get_settings", lambda: Settings(_env_file=None, llm_fake=False))
    monkeypatch.setattr(llm, "client", lambda: fake_client)

    deltas: list[str] = []

    async def on_text(chunk: str) -> None:
        deltas.append(chunk)

    out = asyncio.run(llm.parse_stream(LegalAnswer, "inst", [{"role": "user", "content": "질문"}], on_text))
    assert out.answer == payload["answer"]
    assert len(deltas) >= 2
    assert "".join(deltas) == payload["answer"]


def test_chat_message_history_length_limit():
    """공통 안전장치: 대화 이력 메시지 본문도 4,000자로 제한한다."""
    ok = ChatRequest(message="질문", history=[{"role": "user", "content": "가" * 4000}])
    assert len(ok.history[0].content) == 4000
    with pytest.raises(ValidationError):
        ChatRequest(message="질문", history=[{"role": "user", "content": "가" * 4001}])


def test_chat_rejects_short_client_id_with_400():
    """API.md 공통 규칙: X-Client-Id가 8자 미만이면 채팅에서도 400을 반환한다."""
    async def no_db():
        yield None

    app.dependency_overrides[get_session] = no_db
    try:
        with TestClient(app) as client:
            for path in ("/api/v1/chat", "/api/v1/chat/stream"):
                r = client.post(path, headers={"X-Client-Id": "short"}, json={"message": "체류기간 연장"})
                assert r.status_code == 400
    finally:
        app.dependency_overrides.pop(get_session, None)


def test_search_masks_pii_and_validates_query(monkeypatch):
    """개인정보 보호: /api/v1/search도 식별정보를 마스킹한 뒤 재작성·검색하고 길이·공백을 검사한다."""
    seen: list[str] = []

    async def fake_rewrite(q: str, lang: str, history: list):
        seen.append(q)
        return RewrittenQuery(intent="legal", queries_ko=[q], domains=[], as_of=None, standalone_question=q)

    async def fake_retrieve(session, queries, question, day, domains, **kw):
        seen.extend(queries)
        return []

    monkeypatch.setattr(search_api, "rewrite_query", fake_rewrite)
    monkeypatch.setattr(search_api, "retrieve", fake_retrieve)
    monkeypatch.setattr(search_api.llm, "record_usage", AsyncMock())

    async def no_db():
        yield None

    app.dependency_overrides[get_session] = no_db
    try:
        with TestClient(app) as client:
            ok = client.get("/api/v1/search", params={"q": "제 번호 010-9876-5432 문의"})
            assert ok.status_code == 200
            assert seen and all("010-9876-5432" not in s and "[전화번호 가림]" in s for s in seen)

            assert client.get("/api/v1/search", params={"q": "   "}).status_code == 422
            assert client.get("/api/v1/search", params={"q": "가" * 1001}).status_code == 422
    finally:
        app.dependency_overrides.pop(get_session, None)


def test_questions_and_usage_access_controls(monkeypatch):
    """익명 ID 없는 /questions 접근은 400, 관리자 키 없는 /usage/summary 접근은 403."""
    fake_session = SimpleNamespace(execute=AsyncMock(return_value=SimpleNamespace(mappings=lambda: SimpleNamespace(all=lambda: []))))

    async def no_db():
        yield fake_session

    app.dependency_overrides[get_session] = no_db
    monkeypatch.setattr(questions_api, "get_settings", lambda: Settings(_env_file=None, admin_api_key="top-secret-key"))
    try:
        with TestClient(app) as client:
            assert client.get("/api/v1/questions").status_code == 400
            assert client.get("/api/v1/questions", headers={"X-Client-Id": "short"}).status_code == 400
            assert client.post("/api/v1/questions/1/resolve").status_code == 400

            assert client.get("/api/v1/usage/summary").status_code == 403
            assert client.get("/api/v1/usage/summary", headers={"X-Admin-Key": "wrong"}).status_code == 403
            ok = client.get("/api/v1/usage/summary", headers={"X-Admin-Key": "top-secret-key"})
            assert ok.status_code == 200
    finally:
        app.dependency_overrides.pop(get_session, None)


def test_rate_limit_enforces_429_with_retry_after():
    """요청 속도 제한: 임계치를 넘으면 429와 Retry-After 헤더를 반환한다."""
    rate_limit.reset()
    test_app = FastAPI()

    @test_app.get("/ping", dependencies=[Depends(rate_limit.rate_limit("test-bucket", lambda: 2))])
    def ping():
        return {"ok": True}

    try:
        with TestClient(test_app) as client:
            assert client.get("/ping", headers={"X-Client-Id": CID_A}).status_code == 200
            assert client.get("/ping", headers={"X-Client-Id": CID_A}).status_code == 200
            blocked = client.get("/ping", headers={"X-Client-Id": CID_A})
            assert blocked.status_code == 429
            assert int(blocked.headers["Retry-After"]) >= 1
            # 다른 익명 ID는 별도 한도를 가진다
            assert client.get("/ping", headers={"X-Client-Id": CID_B}).status_code == 200
    finally:
        rate_limit.reset()
        get_settings.cache_clear()


@pytest.mark.db
def test_open_questions_client_isolation_and_cascade_delete(demo_dir):
    """US-06·공통 보안: 타인의 미해결 질문 조회/해결은 차단되고, 분석 삭제 시 연관 질문도 지워진다."""
    h_a = {"X-Client-Id": CID_A}
    h_b = {"X-Client-Id": CID_B}
    data = (demo_dir / "demo-extension-supplement-notice.docx").read_bytes()

    with TestClient(app) as client:
        try:
            up = client.post("/api/v1/documents", headers=h_a, json=document_payload("demo.docx", DOCX, data, "ko"))
            assert up.status_code == 201
            a = up.json()
            aid = a["id"]
            ans = [{"question_id": q["id"], "option_id": q["options"][0]["id"]} for q in a["intake"]["questions"]]
            assert client.post(f"/api/v1/documents/{aid}/answers", headers=h_a, json={"answers": ans}).status_code == 202

            # review 상태까지 대기
            import time

            for _ in range(120):
                cur = client.get(f"/api/v1/documents/{aid}", headers=h_a).json()
                if cur["status"] == "review":
                    break
                time.sleep(0.25)
            assert cur["status"] == "review"

            chat_res = client.post(
                "/api/v1/chat",
                headers=h_a,
                json={"message": "체류기간 연장은 언제까지 하나요?", "lang": "ko", "analysis_id": aid},
            )
            assert chat_res.status_code == 200
            payload = chat_res.json()
            assert payload["follow_up_questions"]
            for c in payload["citations"]:
                if c["verified"]:
                    assert c["effective"] is True

            a_qs = client.get("/api/v1/questions", headers=h_a, params={"analysis_id": aid}).json()
            assert a_qs
            qid = a_qs[0]["id"]

            # 다른 익명 ID(CID_B)는 목록에서 보이지 않고, analysis_id 조회와 resolve 모두 404
            b_all = client.get("/api/v1/questions", headers=h_b).json()
            assert all(item["id"] != qid for item in b_all)
            assert client.get("/api/v1/questions", headers=h_b, params={"analysis_id": aid}).status_code == 404
            assert client.post(f"/api/v1/questions/{qid}/resolve", headers=h_b).status_code == 404

            # 분석 삭제 시 open_questions도 함께 제거된다
            assert client.delete(f"/api/v1/documents/{aid}", headers=h_a).status_code == 204

            async def remaining_for_analysis() -> int:
                async with SessionLocal() as s:
                    return (
                        await s.execute(text("SELECT count(*) FROM open_questions WHERE analysis_id = :aid"), {"aid": aid})
                    ).scalar_one()

            assert client.portal.call(remaining_for_analysis) == 0
        finally:
            client.portal.call(engine.dispose)
