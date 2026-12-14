from collector.parsing import MISSING, get_path, parse_datetime, parse_number


def test_parse_number():
    assert parse_number("1,234") == 1234
    assert parse_number("1.2万") == 12000
    assert parse_number("３.５K") == 3500
    assert parse_number("2億") == 2e8
    assert parse_number("0") == 0
    assert parse_number(0) == 0
    for bad in ("--", "", None, "N/A", "約100", True, float("nan")):
        assert parse_number(bad) is None


def test_parse_datetime():
    assert parse_datetime("2026-12-14 09:00", "Asia/Tokyo").isoformat() == "2026-12-14T00:00:00+00:00"
    assert parse_datetime("2026-12-14T00:00:00Z").isoformat() == "2026-12-14T00:00:00+00:00"
    assert parse_datetime(1765670400).year == 2025
    assert parse_datetime("yesterday") is None


def test_get_path_distinguishes_missing_from_null():
    data = {"a": {"b": [{"c": None}]}}
    assert get_path(data, "a.b.0.c") is None
    assert get_path(data, "a.b.0.d") is MISSING
    assert get_path(data, "a.x") is MISSING
