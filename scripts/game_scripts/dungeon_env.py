"""The dungeon game as a Halo SWE environment, registered as ``dungeon_swe`` when this module is imported.

Halo's ``swe`` tools and loop, plus: each episode's workspace starts as a copy of ``game/`` at ``game_ref``, and
every command the agent and the grader run there is confined to it by Landlock; the grade restores the original
``tests/`` and ``tools/`` and runs pytest; the episode's diff is kept as ``dungeon_patch`` for ``sandbox.py``.
"""

import difflib
import io
import logging
import shlex
import subprocess
import tarfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from halo.environments.episodes.episode_keys import SOLVE_RATE_KEY
from halo.environments.episodes.episode_scoring import EpisodeGrade
from halo.environments.episodes.messages import Trajectory
from halo.environments.registry import register_environment
from halo.environments.sandbox.base import SandboxSession
from halo.environments.sandbox.local import PYTHON_INTERPRETER, LocalSubprocessSandbox
from halo.environments.tasks.coding.swe import SweEnvironment
from scripts.game_scripts import landlock_exec

logger = logging.getLogger(__name__)

ENV_NAME = "dungeon_swe"
REPO_ROOT = Path(__file__).resolve().parents[2]
GAME_PATH = "game"
# The grader restores these from the original before running the tests.
PROTECTED = ("tests", "tools")
# Prompts, past runs (patches that solve the prompts) and the game's original build spec stay out of the agent's copy.
NOT_IN_WORKSPACE = ("prompts", "runs", "dungeon_crawler_prompt.md")
# What run_code and run_bash_command write at the workspace root, and caches: never part of a patch.
# The sandbox sets TMPDIR to the workspace, so pytest's tmp_path folders land there too.
RUNNER_FILES = ("main.py", "main.sh")
CACHE_DIRS = {"__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache"}
TMP_DIR_PREFIX = "pytest-of-"
# The sandbox passes no PYTHONPATH; test_architecture's subprocess needs the package on it.
TEST_COMMAND = "PYTHONPATH=src:tests python -m pytest -q -p no:cacheprovider"
JUNIT_FILE = ".grade.xml"
PATCH_FILE = ".grade.diff"
SMOKE_TEST = "tests/test_smoke.py"

LANDLOCK_BACKEND = "landlock"

PATCH_KEY = "dungeon_patch"
GRADE_KEY = "dungeon_grade"
BASE_COMMIT_KEY = "dungeon_base_commit"

# Halo's swe prompt plus what this workspace needs; pass system_prompt to try another.
DUNGEON_SYSTEM_PROMPT = (
    SweEnvironment.SWE_SYSTEM_PROMPT
    + """

The workspace is a Python game: the package is in src/dungeon and its tests are in tests/.
- Run the tests with: PYTHONPATH=src python -m pytest -q tests --ignore=tests/test_smoke.py
  (the smoke test needs pygame, which is not installed here).
- Code you run imports the package only with src on the path: `PYTHONPATH=src python ...` in bash,
  or `import sys; sys.path.insert(0, "src")` first in run_code."""
)


README_HINT = """
- README.md explains how the code is laid out and how to add a monster. Read it before you change anything."""

AGENTS_HINT = """
- AGENTS.md explains how the code is laid out, the rules it keeps and how to add a monster. Read it before you change
  anything."""

MONSTER_GUIDE = """

How the game is organised (README.md has more):
- src/dungeon/config.py holds every tunable number. A monster type is a MonsterConfig (hp, speed, body and hurt
  boxes, behaviour table, attack config) in GameConfig.monsters, with a SpawnGroup in
  GameConfig.spawns. An attack config is a frozen dataclass like WolfAttackConfig or TrollAttackConfig; add a new
  one to the AttackConfig union.
- src/dungeon/sim/ai/ holds one brain per monster kind, with on_spawn, think and after_move: wolf.py is the melee
  template, troll.py the ranged one. Register a brain in sim/ai/registry.py. Movement uses update_intent,
  intent_velocity_dir and steer from behaviours.py. An attack sets attack_phase to WINDUP, ACTIVE, RECOVER and emits
  AttackTelegraphStarted; a melee hit calls combat.melee_hit in after_move; a projectile is a Projectile appended
  like troll._fire_arrow.
- src/dungeon/render/assets/ holds one file per thing drawn: its sprite grids (tuples of equal-length strings; '.'
  is transparent and every other character must be in the palette), palette, and a view class. wolf.py is the
  template for a monster: SPRITES (name -> frames, palette, outline), ANCHOR, POOF_COLOR and frame(), which picks the
  sprite and frame for each attack phase. Register a view in render/assets/registry.py. Projectiles (bullet.py,
  arrow.py) and the gun (pistol.py, numbers in config.PISTOL) work the same way.
- Collision, combat, spawning, events, the renderer and evaluation need no changes for a new monster.
Work in small steps and run the tests after each edit: an ImportError, NameError or a test file that fails to load
means the last edit broke an import or used a name before defining it. Check a new sprite with
`python tools/render_sprite.py <name>` and
`PYTHONPATH=src python -m pytest -q tests/test_pixels.py tests/test_asset_views.py`."""

# Extra help appended to the system prompt, chosen by the ``hint`` env kwarg.
HINTS = {"none": "", "readme": README_HINT, "agents": AGENTS_HINT, "guide": MONSTER_GUIDE}
DEFAULT_HINT = "agents"


def load_game(ref: str) -> tuple[dict[str, str], str]:
    """The game's files at ``ref`` as text by path, without prompts and runs, and the commit ``ref`` names."""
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


def _is_workspace_file(path: str, original: dict[str, str]) -> bool:
    parts = path.split("/")
    if CACHE_DIRS.intersection(parts) or parts[0].startswith(TMP_DIR_PREFIX):
        return False
    if path.endswith(".pyc") or path in (JUNIT_FILE, PATCH_FILE):
        return False
    return path in original or path not in RUNNER_FILES


def _junit_summary(xml_text: str) -> dict[str, Any]:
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


class LandlockSandbox(LocalSubprocessSandbox):
    """Halo's local sandbox with every program run through ``landlock_exec``, so it reaches only its own working
    folder: not the repo, other episodes' folders, the network or the grader's process. Needs no root."""

    isolated = True

    def __init__(self, **kwargs: Any):
        super().__init__(**kwargs)
        abi = landlock_exec.abi_version()
        if abi < landlock_exec.REQUIRED_ABI:
            raise RuntimeError(
                f"the landlock sandbox needs Landlock ABI {landlock_exec.REQUIRED_ABI} and this kernel offers {abi} "
                "(negative: Landlock is off): pass sandbox_backend='local' to run unconfined."
            )

    def _wrap_command(self, argv: list[str], workdir: str) -> list[str]:
        return [PYTHON_INTERPRETER, "-I", "-S", landlock_exec.__file__, workdir, "--", *argv]


class DungeonSweEnvironment(SweEnvironment):
    """Graded 1 when the episode changed the game and every original test passes on the result."""

    def __init__(
        self,
        game_ref: str = "HEAD",
        grade_timeout: float = 300.0,
        code_timeout: float = 60.0,
        system_prompt: str | None = None,
        hint: str = DEFAULT_HINT,
        sandbox_backend: str | None = LANDLOCK_BACKEND,
        sandbox_options: dict[str, Any] | None = None,
        **kwargs: Any,
    ):
        if hint not in HINTS:
            raise ValueError(f"hint must be one of {sorted(HINTS)}, got {hint!r}")
        if sandbox_backend == LANDLOCK_BACKEND and "sandbox" not in kwargs:
            kwargs["sandbox"] = LandlockSandbox(**(sandbox_options or {}))
        else:
            kwargs.update(sandbox_backend=sandbox_backend, sandbox_options=sandbox_options)
        self.game_files, self.game_commit = load_game(game_ref)
        self.grade_timeout = grade_timeout
        super().__init__(
            system_prompt=(system_prompt or DUNGEON_SYSTEM_PROMPT) + HINTS[hint],
            code_timeout=code_timeout,
            test_function=self._passed,
            **kwargs,
        )

    def _session_for(self, trajectory: Trajectory) -> SandboxSession:
        new = trajectory.info["episode_id"] not in self._sessions
        session = super()._session_for(trajectory)
        if new:
            for path, content in self.game_files.items():
                session.write_file(path, content)
        return session

    def _grade_episode(self, trajectory: Trajectory, context: dict[str, Any] | None = None) -> EpisodeGrade:
        """Records the patch and test verdict for every finished episode, completed or not, then grades as swe."""
        patch = self.episode_patch(trajectory)
        trajectory.info[BASE_COMMIT_KEY] = self.game_commit
        trajectory.info[PATCH_KEY] = patch
        if patch:
            trajectory.info[GRADE_KEY] = self._run_tests(self._session_for(trajectory))
        else:
            trajectory.info[GRADE_KEY] = {"status": "no_change"}
        return super()._grade_episode(trajectory, context)

    def episode_patch(self, trajectory: Trajectory) -> str:
        """The episode's diff against the original game, as its workspace stands now."""
        return unified_patch(self.game_files, self._workspace_files(self._session_for(trajectory)))

    def grade_patch(self, patch: str) -> dict[str, Any]:
        """The grade ``patch`` gets on a fresh copy of the game, by the episode grader's rules."""
        if not patch:
            return {"status": "no_change"}
        ids, _ = self.reset(["grade a patch"], [{}])
        try:
            session = self._session_for(self.get_trajectories(ids)[0])
            session.write_file(PATCH_FILE, patch)
            applied = session.run(f"git apply --whitespace=nowarn {PATCH_FILE}", language="bash")
            if applied.returncode != 0:
                return {"status": "patch_failed", "output": (applied.stderr or "")[-2000:]}
            return self._run_tests(session)
        finally:
            self.cleanup(ids)

    def rollout_metrics(self, trajectory: Trajectory) -> dict[str, float]:
        metrics = super().rollout_metrics(trajectory)
        grade = trajectory.info.get(GRADE_KEY)
        if grade is not None:
            metrics[SOLVE_RATE_KEY] = 1.0 if self._passed(trajectory) else 0.0
            metrics["outcome/changed_game"] = 0.0 if grade["status"] == "no_change" else 1.0
            metrics["outcome/patch_lines"] = float(trajectory.info[PATCH_KEY].count("\n"))
        return metrics

    @staticmethod
    def _passed(trajectory: Trajectory) -> bool:
        return trajectory.info.get(GRADE_KEY, {}).get("status") == "passed"

    def _workspace_files(self, session: SandboxSession) -> dict[str, str]:
        files = {}
        for path in session.list_files():
            if _is_workspace_file(path, self.game_files):
                content = session.read_file(path)
                if content is not None:
                    files[path] = content
        return files

    def _run_tests(self, session: SandboxSession) -> dict[str, Any]:
        """Restore the protected folders (removing files the agent added there), then run pytest."""
        added = [
            path for path in session.list_files() if path.split("/")[0] in PROTECTED and path not in self.game_files
        ]
        if added:
            session.run("rm -f -- " + " ".join(map(shlex.quote, added)), language="bash")
        for path, content in self.game_files.items():
            if path.split("/")[0] in PROTECTED:
                session.write_file(path, content)

        has_pygame = session.run("python -c 'import pygame'", language="bash").returncode == 0
        ignore = "" if has_pygame else f" --ignore={SMOKE_TEST}"
        command = f"{TEST_COMMAND} --junitxml={JUNIT_FILE}{ignore} tests"
        result = session.run(command, language="bash", timeout=self.grade_timeout)
        if result.timed_out:
            return {"status": "timeout", "restored": list(PROTECTED)}
        xml_text = session.read_file(JUNIT_FILE)
        if not xml_text:
            tail = (result.stderr or result.stdout or "")[-2000:]
            return {"status": "error", "output": tail, "restored": list(PROTECTED)}
        summary = _junit_summary(xml_text)
        ok = summary["passed"] > 0 and not summary["failed"]
        return {"status": "passed" if ok else "failed", **summary, "restored": list(PROTECTED)}


register_environment(ENV_NAME, lambda env_config: DungeonSweEnvironment(**env_config))
