"""CLI exit codes and JSON output already implemented in scripts/cli.py.

Login status is stubbed. Nothing here opens a browser or the network.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pytest

import cli
import xhs.login as login


class _Browser:
    def close(self) -> None:
        pass


def test_output_keeps_non_ascii_and_uses_the_given_exit_code(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        cli._output({"message": "未登录"}, exit_code=1)
    assert exc.value.code == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload == {"message": "未登录"}


def test_check_login_exits_0_when_the_session_is_already_logged_in(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(cli, "_connect", lambda _args: (_Browser(), object()))
    monkeypatch.setattr(login, "fetch_qrcode", lambda _page: (b"", "", True))

    with pytest.raises(SystemExit) as exc:
        cli.cmd_check_login(argparse.Namespace())

    assert exc.value.code == 0
    assert json.loads(capsys.readouterr().out)["logged_in"] is True


def test_check_login_exits_1_when_a_qr_code_is_required(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    monkeypatch.setattr(cli, "_connect", lambda _args: (_Browser(), object()))
    monkeypatch.setattr(cli, "_open_file_if_display", lambda _path: None)
    monkeypatch.setattr(login, "fetch_qrcode", lambda _page: (b"png", "", False))
    monkeypatch.setattr(login, "save_qrcode_to_file", lambda _png: str(tmp_path / "qr.png"))
    monkeypatch.setattr(login, "make_qrcode_url", lambda _png: ("http://img.example/qr", "http://login.example"))

    with pytest.raises(SystemExit) as exc:
        cli.cmd_check_login(argparse.Namespace())

    assert exc.value.code == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["logged_in"] is False
    assert "未登录" in payload["hint"]


def test_publish_without_images_exits_2_without_connecting(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    def fail_connect(_args: object) -> None:
        raise AssertionError("publish should not connect when there are no images")

    monkeypatch.setattr(cli, "_connect", fail_connect)
    title = tmp_path / "title.txt"
    content = tmp_path / "content.txt"
    title.write_text("标题\n", encoding="utf-8")
    content.write_text("正文\n", encoding="utf-8")
    args = argparse.Namespace(
        title_file=str(title),
        content_file=str(content),
        images=[],
        tags=None,
        schedule_at=None,
        original=False,
        visibility="",
    )

    with pytest.raises(SystemExit) as exc:
        cli.cmd_publish(args)

    assert exc.value.code == 2
    payload = json.loads(capsys.readouterr().out)
    assert payload["success"] is False
    assert payload["error"] == "没有有效的图片"


def test_uncaught_command_error_exits_2(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def boom(_args: object) -> None:
        raise RuntimeError("爆炸")

    monkeypatch.setattr(cli, "cmd_check_login", boom)
    monkeypatch.setattr(sys, "argv", ["xhs-cli", "check-login"])

    with pytest.raises(SystemExit) as exc:
        cli.main()

    assert exc.value.code == 2
    payload = json.loads(capsys.readouterr().out)
    assert payload["success"] is False
    assert payload["error"] == "爆炸"
