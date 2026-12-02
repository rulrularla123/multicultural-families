"""실행 중인 화면(5173)·서버(8000)를 Chrome으로 조작해 화면 인수 조건을 확인하고 스크린샷을 남긴다.

홈(기본 베트남어) → 한국어 전환·새로고침 → 질문·근거 카드 → 조문 화면 → 가상 DOCX 업로드 → 개인화 질문
→ 분석 결과 → 체크리스트 체크 → 새로고침 후 내 분석에서 다시 열기 순서로 진행한다.
업로드 요청 본문을 가로채 원본 파일·파일명 없이 가린 글자만 가는지도 확인한다.

Playwright는 프로젝트 의존성이 아니다. 별도 가상환경에 설치하고, 설치된 Chrome을 쓴다(브라우저 내려받기 없음).

    python3.12 -m venv /tmp/pw && /tmp/pw/bin/pip install playwright
    /tmp/pw/bin/python scripts/check_ui_flow.py --shots ../docs/images

결과: 확인한 사실을 JSON으로 출력하고, --shots 폴더에 01~05 PNG를 저장한다.
"""

import argparse
import json
import re
from pathlib import Path

from playwright.sync_api import sync_playwright

DEMO = Path(__file__).resolve().parents[1] / "data" / "demo" / "demo-extension-supplement-notice.docx"
CHECKBOX = ".next-action-item input[type=checkbox]"


def run(url: str, shots: Path) -> dict:
    shots.mkdir(parents=True, exist_ok=True)
    facts: dict = {}
    uploads: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_context(viewport={"width": 1280, "height": 860}, device_scale_factor=2).new_page()
        page.on("request", lambda r: uploads.append(r.post_data or "")
                if r.method == "POST" and r.url.rstrip("/").endswith("/api/v1/documents") else None)

        page.goto(url)
        page.wait_for_load_state("networkidle")
        facts["US-08 기본 베트남어 메뉴"] = "Trang chủ" in page.locator("body").inner_text()
        facts["html_lang"] = page.evaluate("document.documentElement.lang")
        page.screenshot(path=shots / "01-home-vi.png")

        page.get_by_role("button", name="한국어").click()
        page.reload()
        page.wait_for_load_state("networkidle")
        body = page.locator("body").inner_text()
        facts["US-08 새로고침 뒤 한국어 유지"] = "질문하기" in body
        facts["공통 법률 자문 아님 안내"] = "법률 자문" in body

        page.get_by_role("button", name="질문하기").first.click()
        page.get_by_placeholder(re.compile("체류기간 연장")).fill("체류기간 연장은 언제까지 신청해야 하나요?")
        page.get_by_role("button", name="보내기").click()
        page.get_by_text("근거 조문", exact=True).first.wait_for(timeout=60000)
        page.wait_for_timeout(500)
        facts["US-01 근거 카드 수"] = page.locator(".citation-card").count()
        facts["US-01 첫 근거 카드 내용"] = page.locator(".citation-card").first.inner_text()
        page.screenshot(path=shots / "02-chat-ko.png")

        page.get_by_role("button", name=re.compile("조문 원문 보기")).first.click()
        page.get_by_text("관련 조문").first.wait_for(timeout=20000)
        page.wait_for_timeout(500)
        body = page.locator("body").inner_text()
        facts["US-02 조문 화면 현행·시행·관련 조문"] = all(k in body for k in ("현행", "시행", "관련 조문"))
        page.screenshot(path=shots / "05-provision-ko.png")

        page.get_by_role("button", name="서류 분석").first.click()
        page.wait_for_timeout(500)
        body = page.locator("body").inner_text()
        facts["US-03 업로드 안내 문구"] = "가린 뒤" in body and "가상 서류" in body
        page.set_input_files("input[type=file]", str(DEMO))
        page.get_by_text("몇 가지만 확인할게요").wait_for(timeout=60000)
        page.wait_for_timeout(500)
        facts["US-03 질문 수 / 왜 묻나요 수"] = [page.locator(".question-card").count(),
                                           page.locator(".question-why").count()]
        start = page.get_by_role("button", name="분석 시작")
        facts["US-03 답하기 전 분석 시작 비활성"] = start.is_disabled()
        page.screenshot(path=shots / "03-questions-ko.png")
        start.click()
        page.wait_for_timeout(800)
        facts["US-03 빠진 질문 안내"] = "모든 질문에 답해 주세요" in page.locator("body").inner_text()
        for card in page.locator(".question-card").all():
            card.locator(".option-pill").first.click()
        page.get_by_role("button", name="분석 시작").click()
        page.get_by_text("준비 체크리스트").first.wait_for(timeout=200000)  # 분석 제한 180초 + 여유
        page.wait_for_timeout(1000)
        body = page.locator("body").inner_text()
        facts["US-04 결과 화면 구성"] = {k: k in body for k in ("한 줄 요약", "조항별 설명", "주의할 점", "준비 체크리스트")}

        page.locator(CHECKBOX).first.click()
        page.wait_for_function(f"document.querySelector('{CHECKBOX}').checked", timeout=15000)
        page.screenshot(path=shots / "04-result-ko.png")
        page.reload()
        page.wait_for_load_state("networkidle")
        page.get_by_role("button", name="내 분석").first.click()
        page.wait_for_timeout(1000)
        page.locator(".table__row").first.click()
        page.get_by_text("준비 체크리스트").first.wait_for(timeout=20000)
        page.wait_for_timeout(800)
        facts["US-05 새로고침 뒤 체크 유지"] = page.evaluate(f"document.querySelector('{CHECKBOX}').checked")
        browser.close()

    sent = json.loads(uploads[0])
    facts["US-03 업로드 요청"] = {
        "키": sorted(sent),
        "파일명 포함": "filename" in sent,
        "원래 식별번호 남음": bool(re.search(r"\d{6}-\d{7}|01[016-9]-\d{3,4}-\d{4}", sent["text"])),
        "가림 표시": sorted(set(re.findall(r"\[[^\]]{1,20} 가림\]", sent["text"]))),
    }
    return facts


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--url", default="http://localhost:5173/")
    ap.add_argument("--shots", type=Path, default=Path("ui-shots"))
    args = ap.parse_args()
    print(json.dumps(run(args.url, args.shots), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
