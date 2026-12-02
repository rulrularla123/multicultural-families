"""API v1 공통 의존성: 브라우저 익명 ID(X-Client-Id) 검증."""

from typing import Annotated

from fastapi import Header, HTTPException


def require_client_id(x_client_id: Annotated[str | None, Header()] = None) -> str:
    """서류 분석 등 본인 식별이 필수인 요청의 X-Client-Id를 검증한다 (8~64자)."""
    cid = (x_client_id or "").strip()
    if not 8 <= len(cid) <= 64:
        raise HTTPException(400, "X-Client-Id header is required.")
    return cid


def optional_client_id(x_client_id: Annotated[str | None, Header()] = None) -> str | None:
    """채팅 등 선택 헤더: 없으면 None, 보냈는데 8~64자가 아니면 400."""
    if x_client_id is None:
        return None
    cid = x_client_id.strip()
    if not cid:
        return None
    if not 8 <= len(cid) <= 64:
        raise HTTPException(400, "X-Client-Id header is required.")
    return cid
