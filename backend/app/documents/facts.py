"""문서에서 뽑은 사실(주장)을 다룬다.

- 인테이크가 뽑은 사실은 source="document", confirmed=False 로 저장한다 (문서가 '주장'하는 값일 뿐).
- 체류 법령은 지금 시행 중인 법령으로 판단하므로 효력 기준일은 오늘(한국 날짜)이다.
"""

import re
from datetime import date

FACT_KEYS = ("doc_type", "residence_status", "expiry_date", "deadline", "amount", "parties", "issuer", "other")

_ISO = re.compile(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b")
_DMY = re.compile(r"\b(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4})\b")
_VI = re.compile(r"ngày\s+(\d{1,2})\s+tháng\s+(\d{1,2})\s+năm\s+(\d{4})", re.I)
# 2026. 11. 9. / 2026년 11월 9일
_KO = re.compile(r"(\d{4})\s*[.년]\s*(\d{1,2})\s*[.월]\s*(\d{1,2})")


def parse_date(value: str | None) -> date | None:
    """ISO(YYYY-MM-DD), DD/MM/YYYY(베트남식 일/월 순서), 'ngày 2 tháng 9 năm 2026'을 읽는다."""
    if not value:
        return None
    s = value.strip()
    for pattern, order in ((_ISO, "ymd"), (_KO, "ymd"), (_DMY, "dmy"), (_VI, "dmy")):
        m = pattern.search(s)
        if not m:
            continue
        a, b, c = (int(x) for x in m.groups())
        y, mo, d = (a, b, c) if order == "ymd" else (c, b, a)
        try:
            return date(y, mo, d)
        except ValueError:
            return None
    return None


def initial_facts(doc_facts: list[dict]) -> list[dict]:
    """인테이크 결과 → 저장용 사실 목록."""
    out = []
    for i, f in enumerate(doc_facts):
        key, value = f.get("key"), (f.get("value") or "").strip()
        if key not in FACT_KEYS or not value:
            continue
        out.append({"id": f"f{i + 1}", "key": key, "label": f.get("label") or key, "value": value,
                    "source": "document", "confirmed": False})
    return out


def public(facts: list[dict]) -> list[dict]:
    return [{k: f[k] for k in ("id", "key", "label", "value", "source", "confirmed")} for f in facts]
