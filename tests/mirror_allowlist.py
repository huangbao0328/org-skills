"""Check that MIRROR_ALLOWLIST and workflows/ name the same skills.

The allowlist is the authority for which skill directories belong in this
repo. This checker only compares directory names and the presence of
SKILL.md. It does not read skill prose and it does not decide whether a
skill's rules are correct.
"""

from __future__ import annotations

from pathlib import Path


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _allowlist_ids(path: Path) -> tuple[list[str], list[str]]:
    problems: list[str] = []
    ids: list[str] = []
    seen: set[str] = set()
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        skill_id = line.strip()
        if not skill_id or skill_id.startswith("#"):
            continue
        if any(ch.isspace() for ch in skill_id) or "/" in skill_id or skill_id in {".", ".."}:
            problems.append(f"MIRROR_ALLOWLIST:{line_no}: invalid skill id {skill_id!r}")
            continue
        if skill_id in seen:
            problems.append(f"MIRROR_ALLOWLIST:{line_no}: duplicate skill id {skill_id}")
            continue
        seen.add(skill_id)
        ids.append(skill_id)
    return ids, problems


def check_mirror(root: Path) -> list[str]:
    """Return human-readable problems. An empty list means the tree matches."""
    allow_path = root / "MIRROR_ALLOWLIST"
    workflows = root / "workflows"
    if not allow_path.is_file():
        return ["MIRROR_ALLOWLIST is missing"]
    if not workflows.is_dir():
        return ["workflows/ is missing"]

    ids, problems = _allowlist_ids(allow_path)
    dirs = sorted(
        entry.name
        for entry in workflows.iterdir()
        if entry.is_dir() and not entry.name.startswith(".")
    )
    id_set = set(ids)
    dir_set = set(dirs)

    for name in dirs:
        if name not in id_set:
            problems.append(f"workflows/{name} is not listed in MIRROR_ALLOWLIST")
    for skill_id in ids:
        if skill_id not in dir_set:
            problems.append(f"MIRROR_ALLOWLIST id {skill_id} has no workflows/{skill_id}/ directory")
            continue
        if not (workflows / skill_id / "SKILL.md").is_file():
            problems.append(f"workflows/{skill_id}/SKILL.md is missing")
    return problems


def main() -> int:
    problems = check_mirror(repo_root())
    if problems:
        print("MIRROR_ALLOWLIST check failed:")
        for problem in problems:
            print(f"- {problem}")
        return 1
    print("MIRROR_ALLOWLIST matches workflows/ and each skill has SKILL.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
