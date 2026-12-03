"""Guards already implemented before a publish reaches the browser."""

from __future__ import annotations

import pytest
from xhs.errors import PublishError, TitleTooLongError
from xhs.publish import _fill_publish_form, fill_publish_form
from xhs.types import PublishImageContent


class _Page:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def input_text(self, _selector: str, _text: str) -> None:
        self.calls.append("input_text")
        raise RuntimeError("length check should have finished before typing")


def test_overlong_title_is_rejected_before_the_page_is_used() -> None:
    page = _Page()
    with pytest.raises(TitleTooLongError) as exc:
        _fill_publish_form(page, "你" * 21, "正文", [], None, False, "")
    assert exc.value.maximum == "20"
    assert page.calls == []


def test_title_at_the_limit_reaches_the_page() -> None:
    page = _Page()
    with pytest.raises(RuntimeError, match="length check"):
        _fill_publish_form(page, "你" * 20, "正文", [], None, False, "")
    assert page.calls == ["input_text"]


def test_image_post_without_images_is_rejected() -> None:
    content = PublishImageContent(title="标题", content="正文", image_paths=[])
    with pytest.raises(PublishError, match="图片不能为空"):
        fill_publish_form(object(), content)
