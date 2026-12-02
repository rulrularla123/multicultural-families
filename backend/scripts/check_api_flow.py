"""실행 중인 서버에 시연용 가상 서류로 API 흐름 전체를 따라가며 인수 조건을 확인한다.

서류 분석(US-03~06)·질문(US-01)·조문(US-02)의 정상·실패·익명 ID 격리 경로를 HTTP로 직접 부른다.
브라우저가 하는 DOCX 글자 추출은 여기서 단순하게 흉내 낸다(문단 글자만 이어 붙임).
분석 건은 만들고 끝에 지운다. LLM_FAKE=true 서버에서 돌리는 것을 기본으로 한다.

    .venv/bin/python scripts/check_api_flow.py               # 기본: http://127.0.0.1:8000
    .venv/bin/python scripts/check_api_flow.py --base http://127.0.0.1:8000

결과: 항목마다 PASS/FAIL을 출력하고, 하나라도 FAIL이면 종료 코드 1.
"""

import argparse
import json
import re
import sys
import time
import uuid
import zipfile
from pathlib import Path

import httpx

DEMO = Path(__file__).resolve().parents[1] / "data" / "demo" / "demo-extension-supplement-notice.docx"
ID_PATTERN = re.compile(r"\d{6}-\d{7}|01[016-9]-\d{3,4}-\d{4}")


def docx_text(path: Path) -> str:
    xml = zipfile.ZipFile(path).read("word/document.xml").decode()
    paras = (re.sub(r"<[^>]+>", "", p) for p in re.findall(r"<w:p[ >].*?</w:p>", xml, re.S))
    return "\n".join(p for p in paras if p.strip())


class Checker:
    def __init__(self, base: str):
        self.http = httpx.Client(base_url=base.rstrip("/") + "/api/v1", timeout=120)
        self.failed = 0
        self.passed = 0

    def req(self, method: str, path: str, body=None, cid: str | None = None, **kw):
        headers = {"X-Client-Id": cid} if cid else {}
        r = self.http.request(method, path, json=body, headers=headers, **kw)
        try:
            data = r.json() if r.content else None
        except ValueError:
            data = None
        return r.status_code, data

    def ok(self, cond: bool, label: str) -> None:
        print(("PASS " if cond else "FAIL ") + label)
        if cond:
            self.passed += 1
        else:
            self.failed += 1


def run(c: Checker) -> None:
    text = docx_text(DEMO)
    me, other = f"check-{uuid.uuid4().hex[:12]}", f"other-{uuid.uuid4().hex[:12]}"
    upload = {"text": text, "format": "docx", "file_size": DEMO.stat().st_size, "page_count": 1, "lang": "vi"}

    s, a = c.req("POST", "/documents", upload, me)
    c.ok(s == 201 and a["status"] == "questions", f"US-03 업로드 201·questions ({s})")
    dump = json.dumps(a, ensure_ascii=False)
    c.ok(not ID_PATTERN.search(dump), f"US-03 응답에 식별번호 없음 (masked_count={a['masked_count']})")
    aid, qs = a["id"], a["intake"]["questions"]
    c.ok(3 <= len(qs) <= 5, f"US-03 개인 상황 질문 3~5개 ({len(qs)}개)")

    c.ok(c.req("GET", f"/documents/{aid}", cid=other)[0] == 404, "US-06 다른 ID 상세 404")
    c.ok(c.req("POST", f"/documents/{aid}/cancel", cid=other)[0] == 404, "US-06 다른 ID 취소 404")
    c.ok(c.req("DELETE", f"/documents/{aid}", cid=other)[0] == 404, "US-06 다른 ID 삭제 404")
    c.ok(aid not in [x["id"] for x in c.req("GET", "/documents", cid=other)[1]], "US-06 다른 ID 목록에 없음")

    s, d = c.req("POST", f"/documents/{aid}/answers", {"answers": []}, me)
    c.ok(s == 422 and bool(d.get("missing_question_ids")), f"US-03 필수 질문 빠짐 422 ({s})")
    c.ok(c.req("GET", f"/documents/{aid}", cid=me)[1]["status"] == "questions", "US-03 빠진 뒤 상태 questions 유지")
    c.ok(c.req("POST", f"/documents/{aid}/checklist", {"index": 0, "done": True}, me)[0] == 409,
         "US-05 questions에서 체크 409")

    answers = []
    for q in qs:
        if q.get("allow_free_text"):
            answers.append({"question_id": q["id"], "text": "제 번호는 010-1234-5678"})
        else:
            answers.append({"question_id": q["id"], "option_id": q["options"][0]["id"]})
    s, d = c.req("POST", f"/documents/{aid}/answers", {"answers": answers}, me)
    c.ok(s == 202, f"US-04 분석 시작 202 ({s})")
    for _ in range(90):
        d = c.req("GET", f"/documents/{aid}", cid=me)[1]
        if d["status"] != "analyzing":
            break
        time.sleep(1)
    c.ok(d["status"] == "review", f"US-04 분석 완료 review ({d['status']})")
    c.ok("010-1234-5678" not in json.dumps(d, ensure_ascii=False), "공통 자유 입력 답변 마스킹")

    r = d["result"] or {}
    for key in ("summary", "clauses", "cautions", "next_actions", "confidence", "needs_expert", "disclaimer"):
        c.ok(key in r, f"US-04 result.{key}")
    cats = {x["category"] for x in r.get("clauses", [])}
    c.ok(cats <= {"must_check", "caution", "general"}, f"US-04 조항 분류 {sorted(cats)}")
    cits = [x for item in r.get("clauses", []) + r.get("cautions", []) for x in item.get("citations", [])]
    fields = {"verified", "verify_error", "version_warning", "translation_status"}
    c.ok(all(fields <= x.keys() for x in cits), f"US-04 인용 {len(cits)}개 검증 필드")
    for pid in {x["provision_id"] for x in cits}:
        c.ok(c.req("GET", "/provisions", params={"id": pid})[0] == 200, f"US-02 인용 조문 조회 {pid}")

    n = len(r.get("next_actions", []))
    c.ok(n > 0, f"US-05 다음 행동 {n}개")
    c.ok(c.req("POST", f"/documents/{aid}/checklist", {"index": n + 5, "done": True}, me)[0] == 422, "US-05 없는 번호 422")
    for k in range(n):
        s, d = c.req("POST", f"/documents/{aid}/checklist", {"index": k, "done": True}, me)
    c.ok(d["status"] == "done", f"US-05 모두 체크 → done ({d['status']})")
    s, d = c.req("POST", f"/documents/{aid}/checklist", {"index": 0, "done": False}, me)
    c.ok(d["status"] == "review", "US-05 하나 풀면 review")
    c.req("POST", f"/documents/{aid}/checklist", {"index": 0, "done": True}, me)
    c.ok(c.req("POST", f"/documents/{aid}/cancel", cid=me)[0] == 409, "US-06 done 취소 409")
    c.ok(c.req("POST", f"/documents/{aid}/answers", {"answers": answers}, me)[0] == 409, "공통 done 분석 재시작 409")
    c.ok(c.req("DELETE", f"/documents/{aid}", cid=me)[0] == 204, "US-06 삭제 204")
    c.ok(c.req("GET", f"/documents/{aid}", cid=me)[0] == 404, "US-06 삭제 뒤 404")

    s, a2 = c.req("POST", "/documents", upload | {"lang": "ko"}, me)
    s, d = c.req("POST", f"/documents/{a2['id']}/cancel", cid=me)
    c.ok(d["status"] == "canceled", "US-06 questions 취소 → canceled")
    c.ok(c.req("POST", f"/documents/{a2['id']}/answers", {"answers": []}, me)[0] == 409, "US-06 canceled 분석 409")
    c.req("DELETE", f"/documents/{a2['id']}", cid=me)

    raw = c.http.post("/documents", content=b"%PDF-1.4", headers={"X-Client-Id": me, "Content-Type": "application/pdf"})
    c.ok(raw.status_code == 415, "US-03 JSON 아닌 업로드 415")
    c.ok(c.req("POST", "/documents", upload | {"file_size": 10_485_761}, me)[0] == 413, "US-03 10,485,761바이트 413")
    s, x = c.req("POST", "/documents", upload | {"file_size": 10_485_760}, me)
    c.ok(s == 201, f"US-03 정확히 10,485,760바이트 201 ({s})")
    if s == 201:
        c.req("DELETE", f"/documents/{x['id']}", cid=me)
    c.ok(c.req("POST", "/documents", upload | {"text": "   "}, me)[0] == 422, "US-03 글자 없음 422")
    c.ok(c.req("POST", "/documents", upload | {"format": "hwp"}, me)[0] in (415, 422), "US-03 hwp 거절")
    c.ok(c.req("GET", "/documents")[0] == 400, "공통 X-Client-Id 없음 400")

    c.ok(c.req("POST", "/chat", {"message": "   "})[0] == 422, "US-01 공백 질문 422")
    c.ok(c.req("POST", "/chat", {"message": "가" * 1001})[0] == 422, "US-01 1,001자 422")
    s, ch = c.req("POST", "/chat", {"message": "Tôi cần gì để gia hạn thời gian lưu trú? 010-1234-5678"})
    c.ok(s == 200 and ch["lang"] == "vi" and bool(ch["citations"]), f"US-01 베트남어 답변·근거 {len(ch['citations'])}개")
    c.ok("010-1234-5678" not in json.dumps(ch, ensure_ascii=False), "US-01 질문 번호 마스킹")
    c.ok(c.req("GET", "/provisions", params={"id": "없는조문"})[0] == 404, "US-02 없는 조문 404")
    c.ok(c.req("GET", "/provisions/related", params={"id": "없는조문"})[0] == 404, "US-02 없는 관련 조문 404")

    with c.http.stream("POST", "/chat/stream", json={"message": "결혼이민 체류기간 연장 서류", "lang": "vi"}) as resp:
        events = [line[7:] for line in resp.iter_lines() if line.startswith("event: ")]
    c.ok(events[:1] == ["stage"] and "delta" in events and events[-1] == "answer",
         f"US-01 스트림 순서 stage→delta→answer ({' '.join(dict.fromkeys(events))})")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--base", default="http://127.0.0.1:8000")
    c = Checker(ap.parse_args().base)
    run(c)
    print(f"\n{c.passed} passed, {c.failed} failed")
    sys.exit(1 if c.failed else 0)


if __name__ == "__main__":
    main()
