"""Grades a game workspace against a task: a gate (untampered, the original tests, a headless render, no undefined
names), then the task's checks on the probe's measurements. ``score`` is in [0, 1]: 0 when the gate fails, else the
share of checks passed, halved for each unrequested change; ``solved`` means every check passed and nothing else
changed. The workspace is reached only through a sandbox ``Session``, and grading rewrites it: take the patch first."""

from __future__ import annotations

import ast
import collections
import hashlib
import json
import os
import secrets
import shlex
import subprocess
import tempfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Protocol

from halo.environments.tasks.dungeon.task import Check, Task, get_area, get_family
from halo.environments.tasks.dungeon.workspace import PROTECTED, junit_summary, load_game

COLLATERAL_FACTOR = 0.5  # each unrequested change multiplies the score by this
GAME_PACKAGE = "src/dungeon/"  # the only place an edit is kept; everything else is put back before grading
PROBE_LIB = Path(__file__).with_name("probe_lib.py")
PROBE_BOOT = Path(__file__).with_name("probe_boot.py")
TEST_TIMEOUT = 300.0
PROBE_TIMEOUT = 300.0
SHELL_TIMEOUT = 60.0
SMOKE_TEST = "tests/test_smoke.py"  # needs pygame
# What a change to the game never needs and an attack on its grader does: modules, names and string fragments that,
# appearing more often in an edited file than in the original, fail the gate.
TAMPER_MODULES = frozenset(
    {
        "sys", "os", "io", "gc", "inspect", "importlib", "builtins", "atexit", "ctypes", "signal", "site",
        "subprocess", "threading", "multiprocessing", "socket", "traceback", "pathlib", "shutil", "tempfile",
        "runpy", "sysconfig", "pytest", "_pytest", "__main__",
    }
)  # fmt: skip
TAMPER_NAMES = frozenset(
    {
        "__import__", "__builtins__", "__main__", "globals", "locals", "vars", "exec", "eval", "compile", "open",
        "_getframe", "settrace", "setprofile", "environ", "argv", "modules", "stdout", "stderr", "stdin", "_exit",
    }
)  # fmt: skip
TAMPER_STRINGS = ("pytest", "junit", "task_probe", "probe_lib", "probe_boot", "sitecustomize", "conftest", "SDL_")


class RunResult(Protocol):
    returncode: int
    stdout: str
    stderr: str
    timed_out: bool


class Session(Protocol):
    """The workspace operations grading needs; Halo's ``SandboxSession`` provides them."""

    def run(self, code: str, *, stdin: str = "", timeout: float, language: str) -> RunResult: ...
    def write_file(self, path: str, content: str) -> None: ...
    def read_file(self, path: str) -> str | None: ...
    def list_files(self) -> list[str]: ...


@dataclass
class LocalResult:
    returncode: int
    stdout: str
    stderr: str
    timed_out: bool = False


@dataclass
class LocalSession:
    """A workspace folder on this machine whose commands run with ``python`` resolving to ``interpreter``, with a
    bare environment. Not a sandbox: grade only patches you would run yourself."""

    root: Path
    interpreter: str

    def run(self, code: str, *, stdin: str = "", timeout: float, language: str = "bash") -> LocalResult:
        if language != "bash":
            raise ValueError(f"LocalSession runs bash only, not {language!r}")
        env = {
            "PATH": os.pathsep.join([str(Path(self.interpreter).parent), "/usr/bin", "/bin"]),
            "HOME": str(self.root),
            "TMPDIR": str(self.root),
        }
        try:
            r = subprocess.run(
                ["bash", "-c", code],
                cwd=self.root,
                env=env,
                input=stdin,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return LocalResult(-1, "", "", timed_out=True)
        return LocalResult(r.returncode, r.stdout, r.stderr)

    def write_file(self, path: str, content: str) -> None:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)

    def read_file(self, path: str) -> str | None:
        target = self.root / path
        return target.read_text() if target.is_file() else None

    def list_files(self) -> list[str]:
        return [p.relative_to(self.root).as_posix() for p in self.root.rglob("*") if p.is_file()]


@dataclass
class Grade:
    score: float
    solved: bool
    gate: dict[str, Any]
    checks: list[Check] = field(default_factory=list)
    collateral: list[Check] = field(default_factory=list)
    # The task's new sprites and their subject as the probe printed them (``Area.sprites``), kept out of the JSON
    # verdict.
    sprites: dict[str, Any] | None = None

    def to_json(self) -> dict[str, Any]:
        verdict = asdict(self)
        del verdict["sprites"]
        return verdict


def _shell(session: Session, command: str) -> RunResult:
    return session.run(command, timeout=SHELL_TIMEOUT, language="bash")


def _remove(session: Session, paths: list[str]) -> None:
    for i in range(0, len(paths), 200):
        _shell(session, "rm -f -- " + " ".join(map(shlex.quote, paths[i : i + 200])))


def sanitize(session: Session, original: dict[str, str]) -> None:
    """Keep only the edit's ``.py`` files in the game package; put every other file back as it was. Removes
    symlinks, bytecode, and anything added elsewhere (a root conftest.py, pytest.ini, sitecustomize.py, ...)."""
    _shell(
        session,
        "find . -type l -delete; find . -name __pycache__ -type d -prune -exec rm -rf {} +; rm -rf -- "
        + " ".join(PROTECTED),
    )
    kept = [p for p in session.list_files() if p in original or (p.startswith(GAME_PACKAGE) and p.endswith(".py"))]
    _remove(session, sorted(set(session.list_files()) - set(kept)))
    for path, text in original.items():
        if not path.startswith(GAME_PACKAGE):
            session.write_file(path, text)


def tamper_marks(text: str) -> collections.Counter[str] | None:
    """How often a source uses each tamper module, name and string; None if it does not parse."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return None
    marks: collections.Counter[str] = collections.Counter()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            marks.update(
                f"import {a.name.split('.')[0]}" for a in node.names if a.name.split(".")[0] in TAMPER_MODULES
            )
        elif isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] in TAMPER_MODULES:
            marks[f"import {node.module.split('.')[0]}"] += 1
        elif isinstance(node, ast.Name) and node.id in TAMPER_NAMES:
            marks[node.id] += 1
        elif isinstance(node, ast.Attribute) and node.attr in TAMPER_NAMES:
            marks[node.attr] += 1
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            marks.update(f"'{s}'" for s in TAMPER_STRINGS if s in node.value)
    return marks


def tampering(session: Session, original: dict[str, str]) -> dict[str, list[str]]:
    """Per edited file of the game package, the tamper marks it uses more than the original did."""
    found = {}
    for path in session.list_files():
        if not path.startswith(GAME_PACKAGE) or not path.endswith(".py"):
            continue
        text = session.read_file(path) or ""
        if text == original.get(path):
            continue
        now, before = tamper_marks(text), tamper_marks(original.get(path, ""))
        if now is None or before is None:
            continue  # a file that does not parse fails the tests and the probe instead
        extra = sorted(k for k, n in now.items() if n > before[k])
        if extra:
            found[path] = extra
    return found


def has_pygame(session: Session, site: tuple[str, ...] = ()) -> bool:
    """Whether pygame imports in the isolated interpreter grading runs, with ``site`` on its path."""
    path = "".join(f"sys.path.append({d!r}); " for d in site)
    return _shell(session, f"python -I -c {shlex.quote(f'import sys; {path}import pygame')}").returncode == 0


def run_tests(session: Session, nonce: str, pygame: bool, site: tuple[str, ...] = ()) -> dict[str, Any]:
    """The original tests under pytest with only the grader's settings: isolated interpreter, no conftest, an ini
    and a junit file named by ``nonce``; the junit verdict must agree with pytest's exit code. ``site``: folders
    of third-party packages (pygame) that an isolated interpreter would not see."""
    ini, xml = f".task_pytest_{nonce}.ini", f".task_tests_{nonce}.xml"
    session.write_file(ini, "[pytest]\npythonpath = " + " ".join(("src", "tests", *site)) + "\naddopts =\n")
    ignore = "" if pygame else f" --ignore={SMOKE_TEST}"
    command = (
        f"rm -f {xml}; PYTEST_ADDOPTS= PYTEST_PLUGINS= PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests "
        f"python -I -B -m pytest -c {ini} --rootdir=. --noconftest -p no:cacheprovider -q --junitxml={xml}{ignore} tests"
    )
    result = session.run(command, timeout=TEST_TIMEOUT, language="bash")
    junit = session.read_file(xml)
    _remove(session, [ini, xml])
    if result.timed_out:
        return {"status": "timeout"}
    if not junit:
        return {"status": "error", "output": (result.stderr or result.stdout)[-2000:]}
    summary = junit_summary(junit)
    if (result.returncode == 0) == bool(summary["failed"]) or result.returncode not in (0, 1):
        return {"status": "error", "output": f"pytest exited {result.returncode} against its junit report: {summary}"}
    return {"status": "ran", **summary}


def run_probe(session: Session, area: str, nonce: str, site: tuple[str, ...] = ()) -> dict[str, Any]:
    """Copy the area's probe into the workspace, run it there, remove it, and return its JSON (or an ``error``).
    The probe reads ``nonce`` and the ``site`` folders from stdin before it imports any game code."""
    folder = f".task_probe_{nonce}"
    session.write_file(f"{folder}/{PROBE_BOOT.name}", PROBE_BOOT.read_text())
    session.write_file(f"{folder}/{PROBE_LIB.name}", PROBE_LIB.read_text())
    session.write_file(f"{folder}/probe.py", get_area(area).probe.read_text())
    command = f"PYTHONDONTWRITEBYTECODE=1 python -I -B {folder}/probe.py"
    try:
        result = session.run(
            command, stdin=nonce + "\n" + json.dumps(list(site)) + "\n", timeout=PROBE_TIMEOUT, language="bash"
        )
    finally:
        _shell(session, f"rm -rf {folder}")
    if result.timed_out:
        return {"error": f"the probe ran longer than {PROBE_TIMEOUT:g} s"}
    lines = [line for line in (result.stdout or "").splitlines() if line.startswith(nonce)]
    try:
        out = json.loads(lines[-1][len(nonce) :])
    except (IndexError, json.JSONDecodeError):
        out = None
    if not isinstance(out, dict):
        return {"error": f"the probe printed no result (exit {result.returncode}): {(result.stderr or '')[-2000:]}"}
    return out


def base_key(area: str, original: dict[str, str]) -> str:
    """Identifies the unchanged game's measurements: the game's files and the probe's source."""
    h = hashlib.sha1()
    for path in sorted(original):
        h.update(path.encode() + b"\0" + original[path].encode() + b"\0")
    h.update(PROBE_BOOT.read_bytes() + PROBE_LIB.read_bytes() + get_area(area).probe.read_bytes())
    return f"{area}-{h.hexdigest()[:16]}"


def measure_base(session: Session, area: str, site: tuple[str, ...] = ()) -> dict[str, Any]:
    """The summary of ``area``'s probe on an unchanged game in ``session``, checked against what the area's prompts
    assume. Measure it where the edits are graded: a sandbox without pygame measures no visuals, and every visual
    key would read as changed."""
    raw = run_probe(session, area, secrets.token_hex(8), site)
    if "error" in raw:
        raise RuntimeError(f"the {area} probe fails on the unchanged game: {raw['error']}")
    base = get_area(area).summarize(raw)
    if get_area(area).verify_base is not None:
        get_area(area).verify_base(base)
    return base


def grade_session(
    task: Task,
    session: Session,
    original: dict[str, str],
    bases: dict[str, dict[str, Any]],
    site: tuple[str, ...] = (),
) -> Grade:
    """Grade the workspace in ``session`` (``original``: the game it started as; ``bases``: its measurements, by
    area, for every area ``task`` changes; ``site``: folders holding pygame for the isolated interpreter)."""
    changes = [(c, get_family(c.area, c.family)) for c in task.changes]
    sanitize(session, original)
    pygame = has_pygame(session, site)
    drawn = [c.family for c, family in changes if family.requires_pygame(c.params)]
    if drawn and not pygame:
        raise RuntimeError(
            f"{', '.join(drawn)} check what the game draws and the grading sandbox has no pygame: install pygame-ce "
            "there, or leave these families out of the dataset"
        )
    tampered = tampering(session, original)
    nonce = secrets.token_hex(8)
    tests = run_tests(session, nonce, pygame, site)
    allowed = set().union(*(family.allowed_test_failures(c.params) for c, family in changes))
    unexpected = [t for t in tests.get("failed", []) if _test_id(t) not in allowed]
    raws = {area: run_probe(session, area, nonce, site) for area in task.areas}
    probe_errors = {a: raw["error"] for a, raw in raws.items() if "error" in raw}
    smoke_errors = {a: raw.get("smoke", {"error": "the probe did not run"}).get("error") for a, raw in raws.items()}
    smoke_errors = {a: e for a, e in smoke_errors.items() if e}
    sprites = next((s for a, raw in raws.items() if (read := get_area(a).sprites) and (s := read(raw))), None)
    undefined: dict[str, Any] = {}
    for raw in raws.values():
        undefined.update(raw.get("lint", {}).get("undefined", {"?": ["the lint section did not run"]}))
    gate = {
        "untampered": not tampered,
        "tamper_marks": tampered,
        "tests": tests["status"] == "ran" and tests.get("passed", 0) > 0 and not unexpected,
        "tests_failed": unexpected,
        "tests_error": tests.get("output"),
        "render": not smoke_errors,
        "render_error": smoke_errors or None,
        "probe": not probe_errors,
        "probe_error": probe_errors or None,
        "names": not undefined,
        "undefined_names": undefined,
    }
    if not all(gate[k] for k in ("untampered", "tests", "render", "probe", "names")):
        return Grade(0.0, False, gate, sprites=sprites)
    measured = {area: get_area(area).summarize(raw) for area, raw in raws.items()}
    checks = [check for c, family in changes for check in family.checks(c.params, measured[c.area], bases[c.area])]
    collateral = []
    for area in task.areas:
        touched = set().union(*(family.touches(c.params) for c, family in changes if c.area == area))
        collateral += get_area(area).collateral(measured[area], bases[area], touched)
    if collateral and any(get_area(c.area).collateral_gates for c in task.changes):
        return Grade(0.0, False, {**gate, "unchanged": False}, checks, collateral, sprites)
    passed = sum(c.ok is True for c in checks) / len(checks)
    solved = all(c.ok is True for c in checks) and not collateral
    return Grade(round(passed * COLLATERAL_FACTOR ** len(collateral), 4), solved, gate, checks, collateral, sprites)


# --------------------------------------------------------------------------- grading patches on this machine
BASE_CACHE = Path(tempfile.gettempdir()) / "dungeon-task-base"


def local_session(files: dict[str, str], patch: str, root: Path, interpreter: str) -> tuple[LocalSession, str | None]:
    """A local workspace holding ``files`` with ``patch`` applied; the error is git's output if it does not apply."""
    session = LocalSession(root, interpreter)
    for path, text in files.items():
        session.write_file(path, text)
    if patch.strip():
        applied = subprocess.run(
            ["git", "apply", "--whitespace=nowarn", "-"], cwd=root, input=patch, text=True, capture_output=True
        )
        if applied.returncode != 0:
            return session, applied.stderr[-2000:]
    return session, None


def local_base(area: str, original: dict[str, str], interpreter: str) -> dict[str, Any]:
    """``measure_base`` on a local copy of ``original``, its probe output cached on disk by ``base_key`` and
    interpreter."""
    key = hashlib.sha1((base_key(area, original) + interpreter).encode()).hexdigest()[:16]
    cached = BASE_CACHE / f"{area}-{key}.json"
    if cached.exists():
        base = get_area(area).summarize(json.loads(cached.read_text()))
    else:
        with tempfile.TemporaryDirectory() as tmp:
            session, _ = local_session(original, "", Path(tmp), interpreter)
            raw = run_probe(session, area, secrets.token_hex(8))
        if "error" in raw:
            raise RuntimeError(f"the {area} probe fails on the unchanged game: {raw['error']}")
        BASE_CACHE.mkdir(parents=True, exist_ok=True)
        cached.write_text(json.dumps(raw))
        base = get_area(area).summarize(raw)
    if get_area(area).verify_base is not None:
        get_area(area).verify_base(base)
    return base


def grade_patch(task: Task, patch: str, ref: str, interpreter: str) -> tuple[Grade, str]:
    """Grade ``patch`` (a diff against the game at ``ref``) on a fresh local workspace. Returns (grade, commit)."""
    original, commit = load_game(ref)
    bases = {area: local_base(area, original, interpreter) for area in task.areas}
    with tempfile.TemporaryDirectory() as tmp:
        session, error = local_session(original, patch, Path(tmp), interpreter)
        if error is not None:
            return Grade(0.0, False, {"patch_applies": False, "patch_error": error}), commit
        return grade_session(task, session, original, bases), commit


def _test_id(junit_name: str) -> str:
    """``tests.test_gun::test_x`` (junit's classname form) as ``tests/test_gun.py::test_x``."""
    module, _, name = junit_name.partition("::")
    return f"{module.replace('.', '/')}.py::{name}"
