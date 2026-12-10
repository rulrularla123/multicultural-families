"""US-01: 공백 거절, LLM 전 마스킹, 인용이 없는 법적 주장 공개 방지."""
import asyncio
from datetime import date
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app import llm
from app.generation.answer import LegalAnswer
from app.generation.verify import CitationCheck, ProvisionInfo, check_citation
from app.retrieval.pipeline import ContextItem
from app.retrieval.rewrite import RewrittenQuery
from app.schemas.chat import ChatRequest
from app.services import qa

CLAIM = "이 경우 신고 의무가 없습니다"
PHONE = "010-9876-5432"


def answer(body="조문을 확인하세요 [1].", markers=(1,)):
    return LegalAnswer(answer=body, citations=[{
        "marker": n, "provision_id": "test:J1", "quote_ko": "모의 조문", "quote_translation": "모의 조문",
    } for n in markers], confidence="high", needs_expert=False, follow_up_questions=[])


def _citation_answer(quote_ko: str) -> LegalAnswer:
    return LegalAnswer(answer="조문을 확인하세요 [1].", citations=[{
        "marker": 1, "provision_id": "test:J1", "quote_ko": quote_ko, "quote_translation": quote_ko,
    }], confidence="high", needs_expert=False, follow_up_questions=[])


def _verify_against(info: ProvisionInfo):
    """모의 _verify 대신 실제 check_citation으로 원문 일치를 검증한다 (events()의 기본값은 항상 통과시킨다)."""
    async def verify(session, item, as_of):
        checks = [check_citation(c.provision_id, c.quote_ko, info) for c in item.citations]
        return item, checks, {c.provision_id: info for c in item.citations}

    return verify


def events(monkeypatch, answers, req=None, analysis=None, *, has_sources=True, verify=None):
    seen = []
    generated = []

    async def rewrite(message, lang, history):
        seen.append((message, history))
        return RewrittenQuery(intent="legal", queries_ko=["체류"], domains=[], as_of=None,
                              standalone_question=message)

    async def generate(question, items, lang, as_of, history, **kwargs):
        seen.append((question, history, kwargs.get("document"), lang))
        item = answers[min(len(generated), len(answers) - 1)].model_copy(deep=True)
        generated.append(item)
        if kwargs.get("on_text"):
            await kwargs["on_text"](item.answer)
        return item

    async def verify_all_ok(session, item, as_of):
        return item, [CitationCheck(c.provision_id, True) for c in item.citations], {}

    context = ContextItem("test:J1", "test", "모의 법령", None, "law", "제1조", "모의 조문", None,
                          date(2000, 1, 1), "in_force", 1.0, "search")
    monkeypatch.setattr(qa, "rewrite_query", rewrite)
    monkeypatch.setattr(qa, "generate_answer", generate)
    monkeypatch.setattr(qa, "_verify", verify or verify_all_ok)
    monkeypatch.setattr(qa, "retrieve", AsyncMock(return_value=[context] if has_sources else []))
    monkeypatch.setattr(qa, "_finish", AsyncMock())

    async def run():
        return [e async for e in qa._answer_stream(None, req or ChatRequest(message="신고 의무"), analysis, llm.Usage())]

    output = asyncio.run(run())
    payload = next(e["data"] for e in output if e["event"] == "answer")
    return payload, output, generated, seen


@pytest.mark.parametrize("message", [" ", "\n\t", "\u3000"])
def test_whitespace_only_question_is_rejected(message):
    with pytest.raises(ValidationError):
        ChatRequest(message=message)


def test_message_history_and_document_are_masked_before_any_llm(monkeypatch):
    req = ChatRequest(message=f"연락처 {PHONE}로 안내해주세요", history=[
        {"role": "user", "content": "외국인등록번호 900101-5123456입니다"},
        {"role": "assistant", "content": "여권 M12345678을 확인하세요"},
    ])
    analysis = qa.AnalysisContext(uuid4(), f"문서 연락처 {PHONE}", f"문서 요약 {PHONE}", None)
    _, _, _, seen = events(monkeypatch, [answer()], req, analysis)
    received = str(seen)
    assert PHONE not in received
    assert "900101-5123456" not in received
    assert "M12345678" not in received
    assert "가림" in received
    assert PHONE in req.message  # API 입력 객체 자체는 변경하지 않는다


@pytest.mark.parametrize("bad", [
    answer(f"{CLAIM} [1].", (2,)),
    answer(f"{CLAIM}.", ()),
    answer(f"안내 [1]. {CLAIM} [2].", (1,)),
    answer(f"{CLAIM} [1].", (1, 1)),
], ids=["orphan", "no-citations", "partial-orphan", "ambiguous-duplicate"])
def test_unresolved_citations_retry_once_then_hide_unsupported_claim(monkeypatch, bad):
    payload, output, generated, _ = events(monkeypatch, [bad])
    assert len(generated) == 2
    assert sum(e["event"] == "reset" for e in output) == 1
    assert CLAIM not in payload["answer"]
    assert payload["citations"] == []
    assert payload["confidence"] == "low" and payload["needs_expert"]
    assert "1345" in payload["answer"]


def test_corrected_citations_after_retry_are_published(monkeypatch):
    payload, _, generated, _ = events(monkeypatch, [answer("안내 [1].", (2,)), answer()])
    assert len(generated) == 2
    assert payload["citations"][0]["verified"] is True
    assert payload["answer"] == "조문을 확인하세요 [1]."
    assert payload["confidence"] == "high"


@pytest.mark.parametrize("second_fails", [False, True])
def test_content_mismatch_citation_retries_once_then_marked_unverified(monkeypatch, second_fails):
    """US-01 (정상): 인용문이 원문과 맞지 않으면 한 번 다시 생성한다. 그래도 맞지 않으면
    빼지 않고 verified=false("원문 확인 필요")로 보여 준다 (US-04의 같은 검증과 같은 기준)."""
    real_text = "체류기간 연장 허가를 받으려는 사람은 체류기간이 끝나기 전에 신청하여야 한다."
    bad_text = "원문에 전혀 없는 지어낸 문장입니다"
    info = ProvisionInfo(id="test:J1", full_text=real_text, jo_id=None, jo_full_text=real_text, valid=True)

    answers = [_citation_answer(bad_text), _citation_answer(bad_text if second_fails else real_text)]
    payload, _, generated, _ = events(monkeypatch, answers, verify=_verify_against(info))

    assert len(generated) == 2  # 인용문이 원문과 맞지 않으면 한 번 다시 생성한다
    cit = payload["citations"][0]
    if second_fails:
        assert cit["verified"] is False and cit["verify_error"]
        assert payload["confidence"] == "low" and payload["needs_expert"]
    else:
        assert cit["verified"] is True and cit["quote_ko"] == real_text
        assert payload["confidence"] == "high"


def test_valid_citations_do_not_request_an_extra_generation(monkeypatch):
    payload, _, generated, _ = events(monkeypatch, [answer()])
    assert len(generated) == 1 and len(payload["citations"]) == 1


@pytest.mark.parametrize("length", [1, 1000])
def test_question_length_boundaries_are_accepted(length):
    assert ChatRequest(message="가" * length).message == "가" * length


def test_question_over_maximum_length_is_rejected():
    with pytest.raises(ValidationError):
        ChatRequest(message="가" * 1001)


@pytest.mark.parametrize("settings, expected", [({}, "vi"), ({"lang": "ko"}, "ko")])
def test_screen_language_reaches_generator_and_answer_stream(monkeypatch, settings, expected):
    req = ChatRequest(message="체류기간 연장", **settings)
    payload, output, _, seen = events(monkeypatch, [answer()], req)
    assert seen[-1][-1] == expected
    stream_events = [event["event"] for event in output]
    assert stream_events.index("delta") < stream_events.index("answer")
    assert payload["citations"][0]["quote_ko"] == "모의 조문"


def test_no_sources_skips_generation_and_offers_consultation(monkeypatch):
    req = ChatRequest(message="체류기간 연장", lang="ko")
    payload, _, generated, _ = events(monkeypatch, [], req, has_sources=False)
    assert generated == [] and payload["citations"] == []
    assert payload["kind"] == "no_results" and "1345" in payload["disclaimer"]
