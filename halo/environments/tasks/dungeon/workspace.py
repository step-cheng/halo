"""The game workspace an episode starts from: which files of ``game/`` it holds at a commit, which the grader
restores, how its tests run, and the diff of an edited copy. Standard library only, so graders run anywhere."""

import difflib
import io
import subprocess
import tarfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[4]
GAME_PATH = "game"
# The grader restores these from the original before running the tests.
PROTECTED = ("tests", "tools")
# The game's original build spec and the pygame wheels the sandbox unpacks (``pydeps``) stay out of the agent's copy.
NOT_IN_WORKSPACE = ("dungeon_crawler_prompt.md", "AGENTS_easy.md", "vendor", "metrics.json")
# The sandbox passes no PYTHONPATH; test_architecture's subprocess needs the package on it.
TEST_COMMAND = "PYTHONPATH=src:tests python -m pytest -q -p no:cacheprovider"
WORKTREE = "worktree"  # a ref meaning the game/ folder as it is on disk, edits included
CACHE_PARTS = {"__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache"}


def load_game(ref: str) -> tuple[dict[str, str], str]:
    """The game's files at ``ref`` as text by path, without prompts and runs, and the commit ``ref`` names.
    ``WORKTREE`` reads ``game/`` from disk instead and names HEAD, the commit its uncommitted edits sit on."""
    if ref == WORKTREE:
        return _worktree_game(), load_game("HEAD")[1]
    commit = subprocess.run(
        ["git", "rev-parse", "--verify", f"{ref}^{{commit}}"],
        cwd=REPO_ROOT, check=True, capture_output=True, text=True,
    ).stdout.strip()  # fmt: skip
    archive = subprocess.run(
        ["git", "archive", "--format=tar", commit, GAME_PATH],
        cwd=REPO_ROOT, check=True, capture_output=True,
    ).stdout  # fmt: skip
    files = {}
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        for member in tar.getmembers():
            path = member.name.removeprefix(GAME_PATH + "/")
            if not member.isfile() or path.split("/")[0] in NOT_IN_WORKSPACE:
                continue
            data = tar.extractfile(member).read()
            try:
                files[path] = data.decode("utf-8")
            except UnicodeDecodeError as exc:
                raise ValueError(f"{GAME_PATH}/{path} at {commit[:12]} is not UTF-8 text") from exc
    return files, commit


def _worktree_game() -> dict[str, str]:
    """``game/`` on disk: the files git tracks or would track, so nothing it ignores (a venv, caches)."""
    listed = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z", GAME_PATH],
        cwd=REPO_ROOT, check=True, capture_output=True, text=True,
    ).stdout.split("\0")  # fmt: skip
    files = {}
    for name in sorted(filter(None, listed)):
        path = REPO_ROOT / name
        rel = path.relative_to(REPO_ROOT / GAME_PATH)
        skipped = rel.parts[0] in NOT_IN_WORKSPACE or CACHE_PARTS.intersection(rel.parts) or path.suffix == ".pyc"
        if path.is_file() and not skipped:
            files[rel.as_posix()] = path.read_text()
    return files


def unified_patch(before: dict[str, str], after: dict[str, str]) -> str:
    """A ``git apply``-able diff from ``before`` to ``after`` (text by path)."""
    chunks = []
    for path in sorted(before.keys() | after.keys()):
        old, new = before.get(path), after.get(path)
        if old == new:
            continue
        header = f"diff --git a/{path} b/{path}\n"
        if old is None:
            header += "new file mode 100644\n"
        elif new is None:
            header += "deleted file mode 100644\n"
        lines = difflib.unified_diff(
            (old or "").splitlines(keepends=True),
            (new or "").splitlines(keepends=True),
            fromfile=f"a/{path}" if old is not None else "/dev/null",
            tofile=f"b/{path}" if new is not None else "/dev/null",
        )
        body = "".join(line if line.endswith("\n") else line + "\n\\ No newline at end of file\n" for line in lines)
        if body:
            chunks.append(header + body)
    return "".join(chunks)


def junit_summary(xml_text: str) -> dict[str, Any]:
    root = ET.fromstring(xml_text)
    suites = [root] if root.tag == "testsuite" else list(root.iter("testsuite"))
    total = sum(int(s.get("tests", 0)) for s in suites)
    skipped = sum(int(s.get("skipped", 0)) for s in suites)
    failed = [
        f"{case.get('classname')}::{case.get('name')}"
        for case in root.iter("testcase")
        if case.find("failure") is not None or case.find("error") is not None
    ]
    return {"passed": total - skipped - len(failed), "failed": failed, "skipped": skipped}
