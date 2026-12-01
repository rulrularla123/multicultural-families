"""검색 디버그용 엔드포인트: LLM 답변 없이 어떤 조문이 검색되는지 확인한다."""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app import llm
from app.common.identity_patterns import mask
from app.core.config import get_settings
from app.core.db import get_session
from app.core.lang import DEFAULT_LANG, Lang, today_kr
from app.core.rate_limit import rate_limit
from app.retrieval.pipeline import retrieve
from app.retrieval.rewrite import resolve_as_of, rewrite_query

router = APIRouter(prefix="/search", tags=["debug"])
_search_limit = rate_limit("search", lambda: get_settings().rate_limit_search_per_min)


@router.get("", dependencies=[Depends(_search_limit)])
async def search(
    q: str = Query(..., min_length=1, max_length=1000),
    lang: Lang | None = None,
    as_of: date | None = None,
    rewrite: bool = True,
    session: AsyncSession = Depends(get_session),
):
    if not q.strip():
        raise HTTPException(422, "Query must contain non-whitespace characters.")
    masked_q, _ = mask(q)
    lang = lang or DEFAULT_LANG
    if rewrite:
        with llm.track_usage() as usage:
            rq = await rewrite_query(masked_q, lang, [])
        await llm.record_usage(session, "chat", "search", usage)
        queries, domains, question = rq.queries_ko or [masked_q], None, rq.standalone_question
        day = resolve_as_of(rq, as_of)
    else:
        queries, domains, question, day = [masked_q], None, masked_q, as_of or today_kr()
    items = await retrieve(
        session, queries, question, day, domains, include_samples=get_settings().include_samples
    )
    return {
        "queries_ko": queries,
        "domains": domains,
        "as_of": day,
        "results": [
            {"provision_id": i.provision_id, "path": i.path, "score": round(i.score, 4), "source": i.source}
            for i in items
        ],
    }
