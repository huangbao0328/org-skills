"""Title length behavior implemented in title_utils.py, including its doctests."""

from __future__ import annotations

import doctest

import title_utils
from title_utils import calc_title_length, truncate_title


def test_calc_title_length_doctests() -> None:
    result = doctest.testmod(title_utils, verbose=False)
    assert result.failed == 0


def test_length_boundaries() -> None:
    assert calc_title_length("你" * 20) == 20
    assert calc_title_length("你" * 21) == 21
    assert calc_title_length("a" * 40) == 20
    assert calc_title_length("a" * 41) == 21
    assert calc_title_length("你好hello") == 5


def test_truncate_title_stops_at_max_length() -> None:
    assert truncate_title("你" * 21) == "你" * 20
    assert calc_title_length(truncate_title("a" * 41)) <= 20
    assert truncate_title("hello") == "hello"
