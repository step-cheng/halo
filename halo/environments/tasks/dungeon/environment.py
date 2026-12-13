"""The dungeon game as a Halo SWE environment (``dungeon_swe``): each episode edits a copy of ``game/`` at
``game_ref`` under Landlock. A row with a ``task`` in its context is graded by the task grader (``grading``), reward
per ``task_reward`` (``binary`` or ``partial``); any other row passes when it changed the game and the original tests
pass. The episode's diff is kept as ``dungeon_patch``, and a solved new monster's or weapon's sprite sheet as
``dungeon_sprites``, for the sprite judges."""

import base64
import dataclasses
import logging
import shlex
from collections.abc import Sequence
from typing import Any

from halo.environments.environment_base import GroupReward
from halo.environments.episodes.episode_keys import COMPLETED_KEY, CONTEXT_KEY, SOLVE_RATE_KEY
from halo.environments.episodes.episode_scoring import EpisodeGrade
from halo.environments.episodes.messages import Message, Trajectory
from halo.environments.sandbox.base import SandboxSession
from halo.environments.sandbox.local import PYTHON_INTERPRETER, LocalSubprocessSandbox
from halo.environments.tasks.coding.swe import SweEnvironment
from halo.environments.tasks.dungeon import (
    areas,  # noqa: F401 - registers the task families
    landlock_exec,
    pydeps,
)
from halo.environments.tasks.dungeon.grading import grade_session, measure_base
from halo.environments.tasks.dungeon.sprite_judge import SpriteRow, build_drawing
from halo.environments.tasks.dungeon.sprite_reward import SPRITES_KEY, SpriteRewardConfig, build_sprite_reward
from halo.environments.tasks.dungeon.task import Task
from halo.environments.tasks.dungeon.workspace import (
    PROTECTED,
    TEST_COMMAND,
    junit_summary,
    load_game,
    unified_patch,
)

logger = logging.getLogger(__name__)

TASK_KEY = "task"
# How a task row's grade becomes the episode's reward: all or nothing, or the fraction of its checks passed (halved
# for every unrequested change).
TASK_REWARDS = ("binary", "partial")
# What run_code and run_bash_command write at the workspace root, and caches: never part of a patch.
# The sandbox sets TMPDIR to the workspace, so pytest's tmp_path folders land there too.
RUNNER_FILES = ("main.py", "main.sh")
CACHE_DIRS = {"__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache"}
TMP_DIR_PREFIX = "pytest-of-"
JUNIT_FILE = ".grade.xml"
PATCH_FILE = ".grade.diff"
SMOKE_TEST = "tests/test_smoke.py"

# Which assistant turns' reasoning the next request carries: "last" is Halo's view (the latest turn only, under
# carry_reasoning); "all" keeps every turn's, as the Muse chat templates render a conversation.
REASONING_HISTORIES = ("last", "all")

LANDLOCK_BACKEND = "landlock"
LOCAL_BACKEND = "local"
# The longest tool result an episode sees, in characters (Halo's default is 16,384).
MAX_OBSERVATION_CHARS = 16384

PATCH_KEY = "dungeon_patch"
GRADE_KEY = "dungeon_grade"
BASE_COMMIT_KEY = "dungeon_base_commit"

# Halo's swe prompt plus what this workspace needs; pass system_prompt to try another.
DUNGEON_SYSTEM_PROMPT = (
    SweEnvironment.SWE_SYSTEM_PROMPT
    + """

The workspace is a Python game: the package is in src/dungeon and its tests are in tests/.
- Run the tests with: PYTHONPATH=src python -m pytest -q tests
- Code you run imports the package only with src on the path: `PYTHONPATH=src python ...` in bash,
  or `import sys; sys.path.insert(0, "src")` first in run_code."""
)


README_HINT = """
- README.md explains how the code is laid out and how to add a monster. Read it before you change anything."""

AGENTS_HINT = """
- AGENTS.md gives an overview of the codebase. Read it before you change anything."""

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


def _is_workspace_file(path: str, original: dict[str, str]) -> bool:
    parts = path.split("/")
    if CACHE_DIRS.intersection(parts) or parts[0].startswith(TMP_DIR_PREFIX):
        return False
    if path.endswith(".pyc") or path in (JUNIT_FILE, PATCH_FILE):
        return False
    return path in original or path not in RUNNER_FILES


class DungeonLocalSandbox(LocalSubprocessSandbox):
    """Halo's local sandbox whose programs also import pygame-ce, from the wheels ``pydeps`` vendors: the Halo image
    has none, and the game's smoke and drawing tests need it."""

    def __init__(self, **kwargs: Any):
        super().__init__(**kwargs)
        self.pydeps = pydeps.ensure_pydeps()

    def _child_env(self, workdir: str) -> dict[str, str]:
        env = super()._child_env(workdir)
        if self.pydeps:
            env.update(PYTHONUSERBASE=self.pydeps, PYGAME_HIDE_SUPPORT_PROMPT="1")
        return env


class LandlockSandbox(DungeonLocalSandbox):
    """Halo's local sandbox with every program run through ``landlock_exec``, so it reaches only its own working
    folder: not the repo, other episodes' folders, the network or the grader's process; it reads pygame-ce's folder
    too. Needs no root."""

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
        read = ["--read", self.pydeps] if self.pydeps else []
        return [PYTHON_INTERPRETER, "-I", "-S", landlock_exec.__file__, workdir, *read, "--", *argv]


class DungeonSweEnvironment(SweEnvironment):
    """Graded 1 when the episode changed the game and every original test passes on the result; for a row with a
    ``task``, by the task grader (see the module docstring)."""

    def __init__(
        self,
        game_ref: str = "HEAD",
        grade_timeout: float = 300.0,
        code_timeout: float = 60.0,
        system_prompt: str | None = None,
        hint: str = DEFAULT_HINT,
        sandbox_backend: str | None = LANDLOCK_BACKEND,
        sandbox_options: dict[str, Any] | None = None,
        max_observation_chars: int = MAX_OBSERVATION_CHARS,
        reasoning_history: str = "last",
        task_reward: str = "binary",
        sprite_reward: dict[str, Any] | None = None,
        **kwargs: Any,
    ):
        if hint not in HINTS:
            raise ValueError(f"hint must be one of {sorted(HINTS)}, got {hint!r}")
        if reasoning_history not in REASONING_HISTORIES:
            raise ValueError(f"reasoning_history must be one of {REASONING_HISTORIES}, got {reasoning_history!r}")
        if task_reward not in TASK_REWARDS:
            raise ValueError(f"task_reward must be one of {TASK_REWARDS}, got {task_reward!r}")
        # A bad key or value fails here, on the trainer's own instance, before any episode runs.
        self.sprite_reward = SpriteRewardConfig(**sprite_reward) if sprite_reward is not None else None
        self.reasoning_history = reasoning_history
        self.task_reward = task_reward
        sandboxes = {LANDLOCK_BACKEND: LandlockSandbox, LOCAL_BACKEND: DungeonLocalSandbox}
        if sandbox_backend in sandboxes and "sandbox" not in kwargs:
            kwargs["sandbox"] = sandboxes[sandbox_backend](**(sandbox_options or {}))
        else:
            kwargs.update(sandbox_backend=sandbox_backend, sandbox_options=sandbox_options)
        self.game_files, self.game_commit = load_game(game_ref)
        self.task_bases: dict[str, dict[str, Any]] = {}  # each task area's measurements of the unchanged game
        self.grade_timeout = grade_timeout
        super().__init__(
            system_prompt=(system_prompt or DUNGEON_SYSTEM_PROMPT) + HINTS[hint],
            code_timeout=code_timeout,
            test_function=self._passed,
            max_observation_chars=max_observation_chars,
            **kwargs,
        )
        if reasoning_history == "all" and not self.carry_reasoning:
            raise ValueError(
                "reasoning_history='all' sends earlier turns' reasoning back, which needs carry_reasoning: true."
            )

    def build_group_reward(self, *, output_dir: str, group_size: int) -> GroupReward | None:
        """The sprite-art reward ``sprite_reward`` asks for, its bank under ``output_dir``; none at weight 0."""
        if self.sprite_reward is None:
            return None
        return build_sprite_reward(self.sprite_reward, output_dir, group_size)

    def observation_view(self, messages: Sequence[Message]) -> list[Message]:
        """Under ``reasoning_history="all"`` every assistant turn keeps its reasoning, so each request only appends to
        the previous one; otherwise Halo's view."""
        if self.reasoning_history == "all":
            return list(messages)
        return super().observation_view(messages)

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
        task = (trajectory.info.get(CONTEXT_KEY) or {}).get(TASK_KEY)
        if patch:
            verdict, sprites = self._grade(self._session_for(trajectory), task)
            trajectory.info[GRADE_KEY] = verdict
            if sprites and verdict["status"] == "passed":
                drawing = build_drawing([SpriteRow.from_probe(row) for row in sprites["rows"]])
                trajectory.info[SPRITES_KEY] = {
                    "subject": sprites["subject"],
                    "rows": drawing.rows,
                    "sheet": base64.b64encode(drawing.sheet).decode(),
                }
        else:
            trajectory.info[GRADE_KEY] = {"status": "no_change"}
        grade = super()._grade_episode(trajectory, context)
        score = trajectory.info[GRADE_KEY].get("score")
        partial = self.task_reward == "partial" and score is not None
        if partial and self.objective_term is not None and trajectory.info.get(COMPLETED_KEY):
            return dataclasses.replace(grade, objective=score)
        return grade

    def episode_patch(self, trajectory: Trajectory) -> str:
        """The episode's diff against the original game, as its workspace stands now."""
        return unified_patch(self.game_files, self._workspace_files(self._session_for(trajectory)))

    def grade_patch(self, patch: str, task: str | dict[str, Any] | None = None) -> dict[str, Any]:
        """The grade ``patch`` gets on a fresh copy of the game, by the episode grader's rules (by the task grader,
        for a ``task``)."""
        if not patch:
            return {"status": "no_change"}
        ids, _ = self.reset(["grade a patch"], [{}])
        try:
            session = self._session_for(self.get_trajectories(ids)[0])
            session.write_file(PATCH_FILE, patch)
            applied = session.run(f"git apply --whitespace=nowarn {PATCH_FILE}", language="bash")
            if applied.returncode != 0:
                return {"status": "patch_failed", "output": (applied.stderr or "")[-2000:]}
            return self._grade(session, task)[0]
        finally:
            self.cleanup(ids)

    def rollout_metrics(self, trajectory: Trajectory) -> dict[str, float]:
        metrics = super().rollout_metrics(trajectory)
        grade = trajectory.info.get(GRADE_KEY)
        if grade is not None:
            metrics[SOLVE_RATE_KEY] = 1.0 if self._passed(trajectory) else 0.0
            metrics["outcome/changed_game"] = 0.0 if grade["status"] == "no_change" else 1.0
            metrics["outcome/patch_lines"] = float(trajectory.info[PATCH_KEY].count("\n"))
            if "score" in grade:
                metrics["outcome/task_score"] = float(grade["score"])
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

    def _grade(
        self, session: SandboxSession, task: str | dict[str, Any] | None
    ) -> tuple[dict[str, Any], list[dict[str, Any]] | None]:
        """The verdict, and the new monster's or weapon's sprites as ``Grade.sprites`` holds them (a task row's grade
        only)."""
        if task is None:
            return self._run_tests(session), None
        return self._grade_task(session, Task.from_json(task))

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
        summary = junit_summary(xml_text)
        ok = summary["passed"] > 0 and not summary["failed"]
        return {"status": "passed" if ok else "failed", **summary, "restored": list(PROTECTED)}

    def _grade_task(self, session: SandboxSession, task: Task) -> tuple[dict[str, Any], list[dict[str, Any]] | None]:
        """The task grader's verdict on the workspace (``passed`` only when every check passes and nothing else
        changed; ``error`` when the grader itself could not run) and the sprites ``Grade.sprites`` read."""
        try:
            for area in task.areas:
                if area not in self.task_bases:
                    self.task_bases[area] = self._measure_base(area)
            grade = grade_session(task, session, self.game_files, self.task_bases, self._site())
        except RuntimeError as exc:
            return {"status": "error", "task_id": task.id, "error": str(exc)}, None
        return {"status": "passed" if grade.solved else "failed", "task_id": task.id, **grade.to_json()}, grade.sprites

    def _measure_base(self, area: str) -> dict[str, Any]:
        """``area``'s measurements of the unchanged game, taken in a sandbox like the ones episodes are graded in."""
        ids, _ = self.reset([f"measure the unchanged game for {area}"], [{}])
        try:
            return measure_base(self._session_for(self.get_trajectories(ids)[0]), area, self._site())
        finally:
            self.cleanup(ids)

    def _site(self) -> tuple[str, ...]:
        """Where the sandbox's pygame lives, for the grader's isolated interpreter (which ignores PYTHONUSERBASE)."""
        base = getattr(self.sandbox, "pydeps", None)
        return (pydeps.site_packages(base),) if base else ()
