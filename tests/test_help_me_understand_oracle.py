"""Automatic oracles for help-me-understand.

These tests check the numeric teaching model and the demo page that implements
it. They do not include the T1–T9 pass/fail rubric, and they do not build a
prompt for a human or model executor.
"""

from __future__ import annotations

import json
import math
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "workflows" / "help-me-understand"
ACCEPTANCE = SKILL / "references" / "acceptance-cases.md"
SOURCE = SKILL / "examples" / "source.md"
DEMO = SKILL / "examples" / "parallel-demo.html"
RUNNER = Path(__file__).with_name("parallel_demo_runner.mjs")

_ROW = re.compile(
    r"^\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|$"
)


def generation_cost(file_count: int, parallel: int, minutes_each: int) -> tuple[int, int]:
    """Batches and total minutes for the fixture formula T = ceil(N / C) × d.

    N = 0 is defined as zero batches and zero minutes. C must be positive.
    """
    if parallel <= 0:
        raise ValueError("parallel count must be positive")
    if file_count == 0:
        return 0, 0
    batches = math.ceil(file_count / parallel)
    return batches, batches * minutes_each


def parse_html_oracle(text: str) -> list[tuple[int, int, int, int, int]]:
    """Read only the 'HTML 已知样例' table: N, C, d, batches, minutes."""
    marker = "## HTML 已知样例"
    start = text.find(marker)
    if start < 0:
        raise AssertionError("acceptance-cases.md has no HTML oracle section")
    rows: list[tuple[int, int, int, int, int]] = []
    for line in text[start:].splitlines():
        if line.startswith("## ") and marker not in line and rows:
            break
        match = _ROW.match(line.strip())
        if match:
            rows.append(tuple(int(part) for part in match.groups()))  # type: ignore[return-value]
    if not rows:
        raise AssertionError("HTML oracle table has no numeric rows")
    return rows


def _run_demo(html: Path, cases: list[dict[str, object]]) -> list[dict[str, object]]:
    completed = subprocess.run(
        ["node", str(RUNNER), str(html), json.dumps(cases)],
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        raise AssertionError(completed.stderr or completed.stdout)
    payload = json.loads(completed.stdout)
    if not isinstance(payload, list):
        raise AssertionError("demo runner did not return a list")
    return payload


def test_source_states_the_ceil_formula() -> None:
    source = SOURCE.read_text(encoding="utf-8")
    assert "T = ceil(N / C) × d" in source
    assert "N = 0 时，T = 0" in source


def test_html_oracle_rows_match_the_formula() -> None:
    rows = parse_html_oracle(ACCEPTANCE.read_text(encoding="utf-8"))
    assert rows, "oracle must name at least one sample"
    for file_count, parallel, minutes_each, batches, total in rows:
        assert generation_cost(file_count, parallel, minutes_each) == (batches, total)


def test_planted_oracle_row_disagrees_with_formula() -> None:
    planted = (10, 3, 2, 3, 6)
    assert generation_cost(10, 3, 2) != (planted[3], planted[4])


def test_demo_keeps_the_teaching_assumption_label() -> None:
    html = DEMO.read_text(encoding="utf-8")
    assert "教学假设，不代表真实预测" in html


def test_demo_matches_html_oracle_and_clears_stale_results() -> None:
    rows = parse_html_oracle(ACCEPTANCE.read_text(encoding="utf-8"))
    cases: list[dict[str, object]] = [
        {"count": n, "parallel": c, "duration": d} for n, c, d, _batches, _total in rows
    ]
    cases.append({"count": "", "parallel": 3, "duration": 2})
    cases.append({"count": 25, "parallel": 3, "duration": 2})
    cases.append({"count": 1.5, "parallel": 3, "duration": 2})

    results = _run_demo(DEMO, cases)

    assert len(results) == len(rows) + 3
    for row, result in zip(rows, results, strict=False):
        _n, _c, _d, batches, total = row
        assert result["batches"] == batches
        assert result["total"] == f"{total} 分钟"
        assert result["errorHidden"] is True
    for result in results[len(rows) :]:
        assert result["total"] == "—"
        assert result["batches"] == 0
        assert result["errorHidden"] is False
        assert result["error"]


def test_planted_wrong_demo_formula_does_not_match_oracle(tmp_path: Path) -> None:
    html = tmp_path / "wrong.html"
    html.write_text(
        """<!doctype html>
        <input id="count" min="0" max="24" value="10">
        <input id="parallel" min="1" max="8" value="3">
        <input id="duration" min="1" max="10" value="2">
        <div id="total"></div><p id="summary"></p><ol id="batches"></ol><p id="error" hidden></p>
        <script>
          const countInput = document.getElementById('count');
          const parallelInput = document.getElementById('parallel');
          const durationInput = document.getElementById('duration');
          const total = document.getElementById('total');
          const summary = document.getElementById('summary');
          const batches = document.getElementById('batches');
          const error = document.getElementById('error');
          function update() {
            const count = Number(countInput.value);
            const parallel = Number(parallelInput.value);
            const duration = Number(durationInput.value);
            error.hidden = true;
            batches.replaceChildren();
            const waves = count / parallel;
            total.textContent = `${waves * duration} 分钟`;
            summary.textContent = 'planted';
          }
          [countInput, parallelInput, durationInput].forEach(input => input.addEventListener('input', update));
          update();
        </script>
        """,
        encoding="utf-8",
    )
    result = _run_demo(html, [{"count": 10, "parallel": 3, "duration": 2}])[0]
    _batches, minutes = generation_cost(10, 3, 2)
    assert result["total"] != f"{minutes} 分钟"
