"""Allowlist parity. Planted trees must fail; the real repo must pass."""

from __future__ import annotations

from pathlib import Path

from mirror_allowlist import check_mirror, repo_root


def _write_skill(root: Path, skill_id: str, with_skill_md: bool = True) -> None:
    skill_dir = root / "workflows" / skill_id
    skill_dir.mkdir(parents=True)
    if with_skill_md:
        (skill_dir / "SKILL.md").write_text("---\nname: x\n---\n", encoding="utf-8")


def _write_allowlist(root: Path, ids: list[str]) -> None:
    (root / "MIRROR_ALLOWLIST").write_text("\n".join(ids) + "\n", encoding="utf-8")


def test_current_repo_allowlist_matches_workflows() -> None:
    assert check_mirror(repo_root()) == []


def test_extra_workflow_directory_fails(tmp_path: Path) -> None:
    _write_skill(tmp_path, "alpha")
    _write_skill(tmp_path, "beta")
    _write_allowlist(tmp_path, ["alpha"])

    problems = check_mirror(tmp_path)

    assert any("workflows/beta is not listed" in problem for problem in problems)


def test_allowlist_id_without_directory_fails(tmp_path: Path) -> None:
    _write_skill(tmp_path, "alpha")
    _write_allowlist(tmp_path, ["alpha", "missing-skill"])

    problems = check_mirror(tmp_path)

    assert any("missing-skill has no workflows/missing-skill/" in problem for problem in problems)


def test_missing_skill_md_fails(tmp_path: Path) -> None:
    _write_skill(tmp_path, "alpha", with_skill_md=False)
    _write_allowlist(tmp_path, ["alpha"])

    problems = check_mirror(tmp_path)

    assert problems == ["workflows/alpha/SKILL.md is missing"]


def test_duplicate_allowlist_id_fails(tmp_path: Path) -> None:
    _write_skill(tmp_path, "alpha")
    _write_allowlist(tmp_path, ["alpha", "alpha"])

    problems = check_mirror(tmp_path)

    assert any("duplicate skill id alpha" in problem for problem in problems)
