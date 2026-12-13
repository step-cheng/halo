"""The sprite-art reward of the dungeon's new-monster and new-weapon tasks: on a group whose every rollout solved its
task, the sprite judges of its subject compare each rollout's sheet with its two neighbours in a shuffled ring of the
group and with ``references`` sheets of the task's bank, and ``weight`` x its mean P(win) joins its reward. Every
solved rollout joins the bank, which every rank holds whole and global rank 0 keeps on disk."""

from __future__ import annotations

import base64
import logging
import math
import random
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, get_args

import requests
from requests.adapters import HTTPAdapter

from halo.env import env_str
from halo.environments.episodes.episode_keys import CONTEXT_KEY, REWARD_COMPONENTS_KEY, solve_verdict
from halo.environments.rollouts.episode_loop import RolloutResult
from halo.environments.tasks.dungeon.sprite_bank import BankSheet, SpriteBank, sheet_digest
from halo.environments.tasks.dungeon.sprite_judge import REWARD_JUDGES, Drawing, Subject, decide, request_line
from halo.environments.tasks.dungeon.task import Task
from halo.inference.endpoints import HOSTED_API_KEY_VARIABLES
from halo.runtime.collectives import broadcast_from_rank0, combine_across_ranks
from halo.runtime.ranks import is_global_main_process

logger = logging.getLogger(__name__)

# A solved new monster's or weapon's sheet as the sprite judges see it:
# {"subject": Subject, "rows": rows_text, "sheet": base64 PNG}.
SPRITES_KEY = "dungeon_sprites"
TASK_KEY = "task"
REWARD_COMPONENT = "reward/sprite_art"
JUDGED_METRIC = "sprite/judged"  # 1 on a rollout of a judged group, 0 on any other
FAILED_CALLS_METRIC = "sprite/failed_call_rate"  # per judged rollout: its calls that gave no probability
# On every rollout of a group holding a solved sheet of the subject: 1 when the group's reward was given, else 0.
SUBJECT_JUDGED_METRIC = "sprite/{subject}/judged"
SUBJECT_ART_METRIC = "sprite/{subject}/art"  # per judged rollout of the subject: its sprite reward
API_KEY_VARIABLE = HOSTED_API_KEY_VARIABLES["openrouter.ai"]

# (judge model, subject, request, drawing A, drawing B) -> P(A), or None when the call gave none.
Judge = Callable[[str, Subject, str, Drawing, Drawing], float | None]


def _per_subject(key: str, value: Any, default: Any) -> dict[Subject, Any]:
    """``value`` for every subject: one value for all, or a mapping of subject to value in which a subject left out
    gets ``default``. Raises on a subject the judges do not know."""
    subjects = get_args(Subject)
    given = value if isinstance(value, Mapping) else dict.fromkeys(subjects, value)
    unknown = set(given) - set(subjects)
    if unknown:
        raise ValueError(f"sprite_reward.{key} names unknown subjects {sorted(unknown)}; known: {list(subjects)}")
    return {subject: given.get(subject, default) for subject in subjects}


@dataclass(frozen=True)
class SpriteRewardConfig:
    """``environment_kwargs.sprite_reward``: the judges averaged and the reward's weight for each subject, the bank
    references each rollout meets and the judge calls in flight. ``judges`` and ``weight`` are each one value for
    every subject or a mapping of subject to value, a subject left out getting the default; both are normalized to
    the mapping. A subject at weight 0 is never judged."""

    judges: Sequence[str] | Mapping[str, Sequence[str]] = REWARD_JUDGES
    references: int = 2
    weight: float | Mapping[str, float] = 1.0
    concurrency: int = 16

    def __post_init__(self) -> None:
        judges = _per_subject("judges", self.judges, REWARD_JUDGES)
        if any(isinstance(models, str) for models in judges.values()):
            raise TypeError("sprite_reward.judges takes lists of model ids, not a bare string")
        judges = {subject: tuple(models) for subject, models in judges.items()}
        if not all(judges.values()):
            raise ValueError(f"sprite_reward.judges names no judge for a subject: {judges}")
        weight = _per_subject("weight", self.weight, 1.0)
        if not all(isinstance(w, int | float) and math.isfinite(w) and w >= 0 for w in weight.values()):
            raise ValueError(f"sprite_reward.weight must be finite and non-negative, got {self.weight}")
        object.__setattr__(self, "judges", judges)
        object.__setattr__(self, "weight", {subject: float(w) for subject, w in weight.items()})
        if self.references < 0 or self.concurrency < 1:
            raise ValueError(
                f"sprite_reward needs references >= 0 and concurrency >= 1, got {self.references} and "
                f"{self.concurrency}"
            )


@dataclass
class _Member:
    """A rollout the judges compare: its result, its drawing and the probabilities of its wins so far."""

    result: RolloutResult
    drawing: Drawing
    wins: list[float] = field(default_factory=list)
    calls: int = 0


def _task(result: RolloutResult) -> Task | None:
    context = (result.trajectory.info.get(CONTEXT_KEY) or {}) if result.trajectory else {}
    return Task.from_json(context[TASK_KEY]) if context.get(TASK_KEY) else None


def _solved_sheet(result: RolloutResult) -> tuple[Subject, Drawing] | None:
    """The subject and sheet of a rollout that counts toward its group's baseline and solved its task, else None."""
    if result.trajectory is None or not result.counts_toward_baseline or not solve_verdict(result.metrics):
        return None
    sprites = result.trajectory.info.get(SPRITES_KEY)
    return (sprites["subject"], Drawing(sprites["rows"], base64.b64decode(sprites["sheet"]))) if sprites else None


def _ring(size: int, rng: random.Random) -> list[tuple[int, int]]:
    """Each member against the next in a shuffled ring, so each meets two others (one pair for two members)."""
    order = list(range(size))
    rng.shuffle(order)
    if size < 3:
        return [(order[0], order[1])] if size == 2 else []
    return [(order[k], order[(k + 1) % size]) for k in range(size)]


def _concatenate(payloads: list[list[BankSheet] | RuntimeError]) -> list[BankSheet]:
    failures = [p for p in payloads if isinstance(p, RuntimeError)]
    if failures:
        raise RuntimeError(f"the sprite reward failed on {len(failures)} rank(s): {failures[0]}")
    return [sheet for sheets in payloads for sheet in sheets]


def build_openrouter_judge(concurrency: int) -> Judge:
    """The Decisions API judge, through one session holding ``concurrency`` connections; raises when the key is
    unset."""
    key = env_str(API_KEY_VARIABLE)
    if not key:
        raise RuntimeError(f"the sprite reward judges through OpenRouter: set {API_KEY_VARIABLE} in the trainer's env")
    session = requests.Session()
    session.headers["Authorization"] = f"Bearer {key}"
    session.mount("https://", HTTPAdapter(pool_connections=1, pool_maxsize=concurrency))
    return lambda model, subject, request, a, b: decide(session, model, subject, request, a, b)["p_a"]


class SpriteArtReward:
    """The group reward ``DungeonSweEnvironment`` gives the trainer when ``sprite_reward`` is set."""

    def __init__(self, config: SpriteRewardConfig, bank_dir: Path, group_size: int, judge: Judge) -> None:
        self.config = config
        self.bank_dir = bank_dir
        self.group_size = group_size
        self.judge = judge
        self.bank: SpriteBank | None = None  # restored on the first step, which knows the step it resumes at

    def apply(self, results: list[RolloutResult], step: int) -> None:
        """COLLECTIVE: adds the sprite reward to every rollout of each of this rank's groups (``group_size``
        contiguous results each) that all solved their task, then adds every rank's solved rollouts to the bank.
        Raises on every rank if any rank failed."""
        if self.bank is None:
            self.bank = SpriteBank(self._restore(step))
        try:
            sheets: list[BankSheet] | RuntimeError = self._judge_groups(results, step)
        except Exception as failure:  # noqa: BLE001 - travels to every rank, which all raise it
            logger.exception("the sprite reward failed on this rank")
            sheets = RuntimeError(f"{type(failure).__name__}: {failure}")
        added = self.bank.add(combine_across_ranks(sheets, _concatenate, what="the sprite bank's new sheets"))
        if is_global_main_process():
            SpriteBank.save(self.bank_dir, added)

    def _restore(self, step: int) -> list[BankSheet]:
        """COLLECTIVE: rank 0's reading of this run's bank: its sheets added before ``step`` (none on a new run)."""
        sheets: list[BankSheet] | RuntimeError = []
        if is_global_main_process():
            try:
                sheets = self._read_bank(step)
            except Exception as failure:  # noqa: BLE001 - travels to every rank, which all raise it
                sheets = RuntimeError(
                    f"restoring the sprite bank failed on rank 0: {type(failure).__name__}: {failure}"
                )
        sheets = broadcast_from_rank0(sheets)
        if isinstance(sheets, RuntimeError):
            raise sheets
        return sheets

    def _read_bank(self, step: int) -> list[BankSheet]:
        """The run's own bank before ``step``; the sheets of the steps a resumed run trains again leave its index."""
        own = SpriteBank.load(self.bank_dir)
        kept = [sheet for sheet in own.sheets() if sheet.step < step]
        if len(kept) < len(own):
            SpriteBank.save(self.bank_dir, kept, replace=True)
        return kept

    def _judge_groups(self, results: list[RolloutResult], step: int) -> list[BankSheet]:
        """Scores each fully solved group in place and returns every solved rollout's bank sheet."""
        assert self.bank is not None
        size = self.group_size
        if len(results) % size:
            raise ValueError(f"{len(results)} results do not split into groups of {size}")
        new_sheets: list[BankSheet] = []
        groups: list[tuple[list[_Member], Subject, str, list[BankSheet], list[tuple[int, int]]]] = []
        for start in range(0, len(results), size):
            group = results[start : start + size]
            task = _task(group[0])
            solved = [_solved_sheet(r) for r in group]
            subjects = {sheet[0] for sheet in solved if sheet is not None}
            if len(subjects) > 1:
                # A rollout that also built what another area probes (a weapon task's rollout adding one monster)
                # shows the wrong subject: its group keeps the task reward alone and banks none of its sheets.
                logger.warning(
                    "task %s: one group's sheets show %s; the group is not judged or banked",
                    task.id if task else "?",
                    sorted(subjects),
                )
                for result in group:
                    if result.trajectory is not None:
                        result.metrics[JUDGED_METRIC] = 0.0
                continue
            subject = next(iter(subjects), None)
            judged = task is not None and subject is not None and all(solved) and self.config.weight[subject] > 0
            for member, (result, sheet) in enumerate(zip(group, solved, strict=True)):
                if result.trajectory is not None:
                    result.metrics[JUDGED_METRIC] = 0.0
                    if subject is not None:
                        result.metrics[SUBJECT_JUDGED_METRIC.format(subject=subject)] = 0.0
                if sheet is not None and task is not None:
                    new_sheets.append(BankSheet(task.id, step, member, sheet[1].rows, sheet[1].sheet))
            if not judged:
                continue
            members = [_Member(r, sheet[1]) for r, sheet in zip(group, solved, strict=True)]
            rng = random.Random(f"{step}:{task.id}:{start}")
            exclude = {sheet_digest(m.drawing.sheet) for m in members}
            references = self.bank.references(task.id, self.config.references, rng, exclude)
            groups.append((members, subject, request_line(task.prompt), references, _ring(size, rng)))
        if groups:
            self._run_calls(groups, step)
        return new_sheets

    def _run_calls(self, groups: list, step: int) -> None:
        """Every comparison of ``groups`` by every judge, sides drawn at random, then each member's reward."""
        jobs = []  # (member, its rival: a member or None for a reference, rival's drawing, subject, request, model, flip)
        for index, (members, subject, request, references, ring) in enumerate(groups):
            rng = random.Random(f"{step}:sides:{index}")
            pairs = [(members[i], members[j], members[j].drawing) for i, j in ring]
            pairs += [(m, None, Drawing(ref.rows, ref.sheet)) for m in members for ref in references]
            for mine, rival, other in pairs:
                for model in self.config.judges[subject]:
                    jobs.append((mine, rival, other, subject, request, model, rng.random() < 0.5))

        def call(job: tuple) -> float | None:
            mine, _, other, subject, request, model, flip = job
            a, b = (other, mine.drawing) if flip else (mine.drawing, other)
            p_a = self.judge(model, subject, request, a, b)
            return None if p_a is None else (1.0 - p_a if flip else p_a)

        with ThreadPoolExecutor(self.config.concurrency) as pool:
            wins = list(pool.map(call, jobs))
        for (mine, rival, *_), p_mine in zip(jobs, wins, strict=True):
            mine.calls += 1
            if rival is not None:
                rival.calls += 1
            if p_mine is not None:
                mine.wins.append(p_mine)
                if rival is not None:
                    rival.wins.append(1.0 - p_mine)
        for members, subject, *_ in groups:
            if any(not m.wins for m in members):
                continue  # a member no call could score: the group keeps its task reward alone
            for m in members:
                self._credit(m, subject)

    def _credit(self, member: _Member, subject: Subject) -> None:
        bonus = self.config.weight[subject] * sum(member.wins) / len(member.wins)
        result = member.result
        result.total_reward += bonus
        result.trajectory.total_reward += bonus
        result.trajectory.info.setdefault(REWARD_COMPONENTS_KEY, {})[REWARD_COMPONENT] = bonus
        result.metrics[REWARD_COMPONENT] = bonus
        result.metrics[SUBJECT_ART_METRIC.format(subject=subject)] = bonus
        result.metrics[SUBJECT_JUDGED_METRIC.format(subject=subject)] = 1.0
        result.metrics[JUDGED_METRIC] = 1.0
        result.metrics[FAILED_CALLS_METRIC] = 1.0 - len(member.wins) / member.calls


def build_sprite_reward(config: SpriteRewardConfig, output_dir: str, group_size: int) -> SpriteArtReward | None:
    """The reward ``config`` sets, judging through OpenRouter, its bank under ``output_dir/sprite_bank``; ``None`` when
    every subject's weight is 0, which makes no judge call and keeps no bank."""
    if not any(config.weight.values()):
        return None
    judge = build_openrouter_judge(config.concurrency)
    return SpriteArtReward(config, Path(output_dir) / "sprite_bank", group_size, judge)
