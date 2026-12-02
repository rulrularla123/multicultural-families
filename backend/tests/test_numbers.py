from app.generation.numbers import check_numbers, extract_numbers


def test_extract_korean_and_vietnamese_units():
    got = {(c.unit, tuple(c.values)) for c in extract_numbers("14일 이내, 3 năm, 100 triệu won, 1억원, 6 tháng")}
    assert got == {("days", (14.0,)), ("years", (3.0,)), ("krw", (100_000_000.0,)), ("months", (6.0,))}


def test_number_check_against_provision():
    src = [("출입국관리법:J36", "체류지를 변경한 날부터 15일 이내에 전입신고를 하여야 한다.")]
    ok, bad = check_numbers("Trong vòng 15 ngày (15일 이내). Không phải 14 ngày.", src)[:2]
    assert ok.status == "verified" and ok.provision_id == "출입국관리법:J36"
    assert bad.status == "not_found" and bad.missing == [14]


def test_same_number_in_different_unit_is_not_verified():
    [result] = check_numbers("15 ngày", [("예시법:J1", "15개월")])
    assert result.status == "not_found" and result.missing == [15]


def test_compound_korean_currency_units():
    got = {
        (c.text, tuple(c.values), c.unit)
        for c in extract_numbers("1천만원, 3천500만원, 2백만원, 5십만원, 1억 5천만원, 1천만~3천만원")
    }
    assert ("1천만원", (10_000_000.0,), "krw") in got
    assert ("3천500만원", (35_000_000.0,), "krw") in got
    assert ("2백만원", (2_000_000.0,), "krw") in got
    assert ("5십만원", (500_000.0,), "krw") in got
    assert ("1억 5천만원", (150_000_000.0,), "krw") in got
    assert ("1천만~3천만원", (10_000_000.0, 30_000_000.0), "krw") in got


def test_vietnamese_million_won_matches_korean_compound_fine():
    first, second = check_numbers(
        "Phạt tối đa 30 triệu won hoặc 60 triệu won",
        [("출입국관리법:J94", "3년 이하의 징역 또는 3천만원 이하의 벌금에 처한다.")],
    )
    assert first.status == "verified" and first.provision_id == "출입국관리법:J94"
    assert second.status == "not_found" and second.missing == [60_000_000]
