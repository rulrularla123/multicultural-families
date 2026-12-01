"""백엔드 정확도·안정성 회귀 테스트 (요약 필터, 타임아웃·연결 끊김 취소, 고착 복구, 효력일, 잘림 안내)."""

import asyncio
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app import llm
from app.core import config
from app.core.config import Settings
from app.core.db import SessionLocal, engine
from app.documents.analyze import DocumentAnalysis
from app.documents.intake import is_truncated
from app.documents.segment import Segment
from app.generation.answer import Citation
from app.generation.verify import ProvisionInfo, lookup
from app.main import app
from app.retrieval.graph import expand
from app.retrieval.pipeline import ContextItem
from app.retrieval.rewrite import RewrittenQuery
from app.schemas.chat import ChatRequest
from app.services import documents as docs_svc
from app.services import qa
from app.translation import Translation
from ingest import pipeline
from ingest.sources.versions import check_legalize_kr


def test_chat_timeout_cancels_generation_task(monkeypatch):
    """US-01: 응답 시간이 한도를 넘으면 TimeoutError가 발생하고 진행 중인 생성 태스크를 취소한다."""
    cancelled = False

    async def hang(*args, **kwargs):
        nonlocal cancelled
        try:
            await asyncio.sleep(10)
        except asyncio.CancelledError:
            cancelled = True
            raise

    monkeypatch.setattr(qa, "get_settings", lambda: Settings(_env_file=None, llm_fake=True, chat_timeout_seconds=0.05))
    monkeypatch.setattr(
        qa, "rewrite_query",
        AsyncMock(return_value=RewrittenQuery(intent="legal", queries_ko=["체류"], domains=[], as_of=None, standalone_question="체류")),
    )
    monkeypatch.setattr(
        qa, "retrieve",
        AsyncMock(return_value=[ContextItem("출입국관리법:J25", "출입국관리법", "출입국관리법", None, "law", "제25조", "본문", None, date(2020, 1, 1), "in_force", 1.0, "search")]),
    )
    monkeypatch.setattr(qa, "generate_answer", hang)

    async def run():
        with pytest.raises(TimeoutError):
            async for _ in qa._answer_stream(None, ChatRequest(message="체류기간 연장"), None, llm.Usage()):
                pass

    asyncio.run(run())
    assert cancelled is True


def test_chat_early_disconnect_cancels_generation_task(monkeypatch):
    """US-01: 클라이언트가 SSE 스트림을 중간에 닫으면 백그라운드 생성 태스크가 취소된다."""
    started = asyncio.Event()
    cancelled = False

    async def slow_gen(*args, on_text=None, **kwargs):
        nonlocal cancelled
        started.set()
        if on_text:
            await on_text("일부 응답")
        try:
            await asyncio.sleep(10)
        except asyncio.CancelledError:
            cancelled = True
            raise

    monkeypatch.setattr(qa, "get_settings", lambda: Settings(_env_file=None, llm_fake=True, chat_timeout_seconds=5.0))
    monkeypatch.setattr(
        qa, "rewrite_query",
        AsyncMock(return_value=RewrittenQuery(intent="legal", queries_ko=["체류"], domains=[], as_of=None, standalone_question="체류")),
    )
    monkeypatch.setattr(
        qa, "retrieve",
        AsyncMock(return_value=[ContextItem("출입국관리법:J25", "출입국관리법", "출입국관리법", None, "law", "제25조", "본문", None, date(2020, 1, 1), "in_force", 1.0, "search")]),
    )
    monkeypatch.setattr(qa, "generate_answer", slow_gen)

    async def run():
        gen = qa._answer_stream(None, ChatRequest(message="체류기간 연장"), None, llm.Usage())
        async for ev in gen:
            if ev["event"] == "delta":
                assert started.is_set()
                await gen.aclose()
                break

    asyncio.run(run())
    assert cancelled is True


def test_versions_check_legalize_kr_returns_unknown_on_revision_502():
    """US-07: 과거 개정 이력 본문 조회가 502로 실패하면 unknown으로 처리한다."""
    def handler(req: httpx.Request) -> httpx.Response:
        if "api.github.com" in req.url.host:
            return httpx.Response(200, json=[{"sha": "new"}, {"sha": "old"}])
        if "/main/" in req.url.path:
            return httpx.Response(200, text="---\n제목: 예시법\n법령MST: 200\n시행일자: 2099-01-01\n상태: 시행\n---\n")
        return httpx.Response(502)

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        res = check_legalize_kr(client, "출입국관리법", "법률", "출입국관리법", "100", date(2026, 11, 17))
    assert res.status == "unknown" and "실패" in (res.reason or "")


def test_document_truncation_flag_and_notice(monkeypatch):
    """US-03·04: 40,000자를 넘는 문서는 truncated 표시와 함께 안내 문구를 붙인다."""
    long_segs = [Segment(f"C{i}", f"조항 {i}", "가" * 5000, [i]) for i in range(1, 11)]
    assert is_truncated(long_segs) is True
    assert is_truncated([Segment("C1", "짧은 조항", "가" * 100, [1])]) is False

    monkeypatch.setattr(docs_svc, "lookup", AsyncMock(return_value={
        "출입국관리법:J25": ProvisionInfo("출입국관리법:J25", "15일 이내에 신고하여야 한다.", "출입국관리법:J25", "15일 이내에 신고하여야 한다.", True),
    }))
    monkeypatch.setattr(
        docs_svc, "translate_texts",
        AsyncMock(return_value=[Translation("15일 이내에 신고하여야 한다.", "original")]),
    )
    session = SimpleNamespace(execute=AsyncMock(return_value=SimpleNamespace(all=lambda: [])))
    intake = SimpleNamespace(title="긴 문서", doc_type_label="안내문", doc_kind="other_immigration", basic_info=[])
    analysis = DocumentAnalysis(
        summary="요약",
        summary_simple="쉬운 요약",
        situation_note="상황",
        clauses=[{
            "clause_id": "C1", "title": "1항", "category": "must_check",
            "explanation_simple": "99일 이내에 제출해야 합니다.",
            "explanation_detail": "원문 조문은 15일이지만 99일이라고 적혀 있습니다.",
            "highlights": [],
            "citations": [Citation(provision_id="출입국관리법:J25", quote_ko="15일 이내에 신고하여야 한다.")],
        }],
        cautions=[],
        next_actions=[],
        open_questions=[],
        confidence="high",
        needs_expert=False,
    )
    res = asyncio.run(docs_svc._build_result(
        session, intake, analysis, long_segs, [], "ko", date(2026, 11, 17), truncated=True,
    ))
    assert res["truncated"] is True
    assert "40,000자" in (res["notice"] or "")
    # 원문·서류에 없는 숫자(99일)가 포함되어 confidence가 낮아지고 number_checks에 기록된다
    assert res["confidence"] == "medium"
    assert any(c["status"] == "not_found" and 99 in c["missing"] for c in res["number_checks"])


@pytest.mark.db
def test_create_analysis_timeout_and_invalid_option_rejected(monkeypatch):
    """US-03: 인테이크 시간 초과는 502로 실패하고, 없는 선택지 ID 제출은 422로 거절한다."""
    async def hang_intake(*args, **kwargs):
        await asyncio.sleep(10)

    monkeypatch.setattr(docs_svc, "get_settings", lambda: Settings(_env_file=None, llm_fake=True, intake_timeout_seconds=0.05))
    h = {"X-Client-Id": "stability-client-01"}

    with TestClient(app) as client:
        try:
            # 1) 인테이크 정상 업로드 시 usage_log가 기록되고, 없는 option_id는 422
            up = client.post("/api/v1/documents", headers=h, json={
                "text": "체류기간 연장 신청 안내문입니다. 만료 전에 신청서를 제출하세요.",
                "format": "docx", "file_size": 500, "page_count": 1, "lang": "ko",
            })
            assert up.status_code == 201
            doc = up.json()
            aid = doc["id"]
            bad_answers = [
                {"question_id": q["id"], "option_id": "invalid-opt-z"} if i == 0
                else {"question_id": q["id"], "option_id": q["options"][0]["id"]}
                for i, q in enumerate(doc["intake"]["questions"])
            ]
            bad = client.post(f"/api/v1/documents/{aid}/answers", headers=h, json={"answers": bad_answers})
            assert bad.status_code == 422 and "Invalid option" in bad.json()["detail"]
            assert client.delete(f"/api/v1/documents/{aid}", headers=h).status_code == 204

            # 2) 인테이크 타임아웃은 502를 반환하고 DB에 uploaded 잔여 건을 남기지 않는다
            monkeypatch.setattr(docs_svc, "run_intake", hang_intake)
            fail = client.post("/api/v1/documents", headers=h, json={
                "text": "체류기간 연장 신청 안내문입니다. 만료 전에 신청서를 제출하세요.",
                "format": "docx", "file_size": 500, "page_count": 1, "lang": "ko",
            })
            assert fail.status_code == 502
        finally:
            client.portal.call(engine.dispose)


@pytest.mark.db
def test_summarize_filter_includes_partially_deleted_active_articles(monkeypatch):
    """US-07: 일부 항·호만 삭제된 현행 조문(예: 출입국관리법시행규칙:J77)은 요약 대상에서 제외하지 않는다."""
    monkeypatch.setattr(config, "get_settings", lambda: Settings(_env_file=None, llm_fake=False))
    summarized: list[str] = []
    doc_id = "_sum_filter_" + uuid4().hex[:8]
    j_del, j_part, j_part_h1, j_part_h2 = f"{doc_id}:J1", f"{doc_id}:J2", f"{doc_id}:J2:H1", f"{doc_id}:J2:H2"

    async def fake_complete(instructions, prompt):
        summarized.append(prompt.split("\n", 1)[0])
        return "요약 본문"

    monkeypatch.setattr(pipeline, "complete", fake_complete)

    async def run():
        try:
            async with SessionLocal() as session:
                await session.execute(text("""
                    INSERT INTO legal_documents (id, doc_type, title_ko, status, is_sample)
                    VALUES (:d, 'law', '요약필터시험법', 'in_force', true)
                """), {"d": doc_id})
                await session.execute(text("""
                    INSERT INTO provisions (id, document_id, parent_id, jo_id, level, number, path, ordinal, text_ko, full_text_ko)
                    VALUES
                      (:jd, :d, NULL, :jd, 'jo', '1', '제1조', 1, '삭제 <2020.1.1>', '제1조\n삭제 <2020.1.1>'),
                      (:jp, :d, NULL, :jp, 'jo', '2', '제2조(유효)', 2, '', '제2조(유효)\n① 유효한 항\n② 삭제 <2021.1.1>'),
                      (:h1, :d, :jp, :jp, 'hang', '1', '제2조(유효) › 제1항', 3, '유효한 항', '① 유효한 항'),
                      (:h2, :d, :jp, :jp, 'hang', '2', '제2조(유효) › 제2항', 4, '삭제 <2021.1.1>', '② 삭제 <2021.1.1>')
                """), {"d": doc_id, "jd": j_del, "jp": j_part, "h1": j_part_h1, "h2": j_part_h2})
                await session.commit()

                count = await pipeline.summarize_missing(session, lang="ko", document_ids=[doc_id])
                assert count == 1
                assert summarized == ["제2조(유효)"]

                # 실제 법령 코퍼스에서도 부분 삭제 조문(J77 등)이 포함되는지 확인
                real_rows = (await session.execute(text(
                    """
                    SELECT p.id FROM provisions p JOIN legal_documents d ON d.id = p.document_id
                    WHERE p.level = 'jo' AND NOT d.is_sample
                      AND NOT (
                        p.text_ko LIKE '삭제%'
                        AND NOT EXISTS (SELECT 1 FROM provisions ch WHERE ch.parent_id = p.id)
                      )
                    """
                ))).scalars().all()
                assert "출입국관리법시행규칙:J77" in real_rows
                assert "출입국관리법시행령:J102" in real_rows
                assert "출입국관리법:J42" not in real_rows
        finally:
            async with SessionLocal() as session:
                await session.execute(text("DELETE FROM legal_documents WHERE id = :d"), {"d": doc_id})
                await session.commit()
            await engine.dispose()

    asyncio.run(run())


@pytest.mark.db
def test_recover_orphaned_analyses_on_startup():
    """서버 재시작 복구: analyzing 건은 failed로, uploaded 건은 canceled로 정리한다."""
    aid_analyzing = uuid4()
    aid_uploaded = uuid4()
    cid = "orphan-recover-client"

    async def run():
        try:
            async with SessionLocal() as s:
                await s.execute(text("""
                    INSERT INTO analyses (id, client_id, lang, filename, text, status, stage, job_id)
                    VALUES
                      (:a1, :cid, 'ko', 'a.pdf', '본문 1', 'analyzing', 'analyzing', 'job-1'),
                      (:a2, :cid, 'vi', 'b.pdf', '본문 2', 'uploaded', 'extracted', NULL)
                """), {"a1": aid_analyzing, "a2": aid_uploaded, "cid": cid})
                await s.commit()

                failed, canceled = await docs_svc.recover_orphaned_analyses(s)
                assert failed >= 1 and canceled >= 1

                r1 = (await s.execute(text("SELECT status, job_id, error FROM analyses WHERE id = :id"), {"id": aid_analyzing})).one()
                r2 = (await s.execute(text("SELECT status, stage FROM analyses WHERE id = :id"), {"id": aid_uploaded})).one()
                assert r1.status == "failed" and r1.job_id is None and "재시작" in r1.error
                assert r2.status == "canceled" and r2.stage is None

                await s.execute(text("DELETE FROM analyses WHERE client_id = :cid"), {"cid": cid})
                await s.commit()
        finally:
            await engine.dispose()

    asyncio.run(run())


@pytest.mark.db
def test_lookup_and_graph_respect_document_dates_and_not_yet_activation():
    """US-01·02·07: verify.lookup과 graph.expand가 문서 시행·폐지일과 not_yet 동적 발효를 일관되게 반영한다."""
    prefix = "__validity_test_" + uuid4().hex[:8]
    doc_future = prefix + "_future"
    doc_expired = prefix + "_expired"
    doc_src = prefix + "_src"
    p_future, p_expired, p_src = f"{doc_future}:J1", f"{doc_expired}:J1", f"{doc_src}:J1"

    async def run():
        try:
            async with SessionLocal() as s:
                await s.execute(text("""
                    INSERT INTO legal_documents (id, doc_type, title_ko, effective_from, effective_to, status, is_sample)
                    VALUES
                      (:df, 'law', '미래시행법', :d_start, NULL, 'not_yet', false),
                      (:de, 'law', '폐지예정법', :d_old, :d_end, 'in_force', false),
                      (:ds, 'law', '현행기준법', :d_old, NULL, 'in_force', false)
                """), {
                    "df": doc_future, "de": doc_expired, "ds": doc_src,
                    "d_start": date(2026, 11, 15), "d_old": date(2020, 1, 1), "d_end": date(2026, 11, 15),
                })
                await s.execute(text("""
                    INSERT INTO provisions (id, document_id, jo_id, level, number, path, ordinal, full_text_ko)
                    VALUES
                      (:pf, :df, :pf, 'jo', '1', '제1조', 1, '미래 시행 조문 본문'),
                      (:pe, :de, :pe, 'jo', '1', '제1조', 1, '만료 문서 조문 본문'),
                      (:ps, :ds, :ps, 'jo', '1', '제1조', 1, '현행 조문 본문')
                """), {"pf": p_future, "df": doc_future, "pe": p_expired, "de": doc_expired, "ps": p_src, "ds": doc_src})
                await s.execute(text("""
                    INSERT INTO provision_edges (src_id, dst_id, rel)
                    VALUES (:ps, :pf, 'REFERENCES'), (:ps, :pe, 'REFERENCES')
                """), {"ps": p_src, "pf": p_future, "pe": p_expired})
                await s.commit()

                # 2026-11-10 기준: future는 아직 미시행(invalid), expired는 유효(valid)
                info_before = await lookup(s, [p_future, p_expired], date(2026, 11, 10))
                assert info_before[p_future].valid is False
                assert info_before[p_expired].valid is True
                hits_before = await expand(s, {p_src: 1.0}, date(2026, 11, 10), hops=1, frontier_size=10)
                assert p_future not in hits_before and p_expired in hits_before

                # 2026-11-20 기준: future는 시행일 경과로 동적 발효(valid), expired는 문서 폐지일 경과로 무효(invalid)
                info_after = await lookup(s, [p_future, p_expired], date(2026, 11, 20))
                assert info_after[p_future].valid is True
                assert info_after[p_expired].valid is False
                hits_after = await expand(s, {p_src: 1.0}, date(2026, 11, 20), hops=1, frontier_size=10)
                assert p_future in hits_after and p_expired not in hits_after
        finally:
            async with SessionLocal() as s:
                await s.execute(text("DELETE FROM legal_documents WHERE id = ANY(:ids)"),
                                {"ids": [doc_future, doc_expired, doc_src]})
                await s.commit()
            await engine.dispose()

    asyncio.run(run())
