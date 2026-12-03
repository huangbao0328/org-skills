"""Risk-level branches already implemented by xhs.risk_analyzer.analyze.

Synthetic log rows only. This does not call Xiaohongshu and does not encode
any evasion procedure.
"""

from __future__ import annotations

from xhs.risk_analyzer import analyze


def _entry(**fields: object) -> dict[str, object]:
    base: dict[str, object] = {
        "category": "page_nav",
        "status": 200,
        "path": "/",
        "host": "www.xiaohongshu.com",
    }
    base.update(fields)
    return base


def test_empty_log_is_unknown() -> None:
    report = analyze([])
    assert report["risk_level"] == "unknown"
    assert report["total_requests"] == 0


def test_signature_failure_is_high() -> None:
    report = analyze([_entry(category="signature_failure", status=302, errorCode="300031")])
    assert report["risk_level"] == "high"


def test_http_461_is_medium() -> None:
    report = analyze([_entry(category="business_api", status=461, path="/api/sns/web/v1/feed")])
    assert report["risk_level"] == "medium"


def test_ordinary_success_is_safe() -> None:
    report = analyze([_entry()])
    assert report["risk_level"] == "safe"
    assert report["high_risk_signals"] == []
