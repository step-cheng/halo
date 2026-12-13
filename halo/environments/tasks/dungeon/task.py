"""What a dungeon task is and how a task family is declared and registered. An area (``monsters``, ``weapons``,
``new_monsters``, ``new_weapons``) is a package beside this module holding a ``probe.py`` that runs inside the game
workspace, and a ``grading`` module of ``Family`` subclasses that check what the probe measures."""

from __future__ import annotations

import dataclasses
import hashlib
import json
import random
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any, ClassVar, Literal

Split = Literal["train", "eval"]
Tier = Literal["easy", "medium", "hard"]
Files = dict[str, str]  # workspace path -> text, e.g. "src/dungeon/config.py"
# Closes a request that changes one thing; a combined task says it once, at the end.
KEEP = " Leave everything else about the game as it is."


@dataclass(frozen=True)
class Template:
    """One wording of a family's request. ``split`` keeps eval wordings out of training."""

    id: str
    text: Callable[[dict[str, Any]], str]
    split: Split = "train"


@dataclass(frozen=True)
class Change:
    """One requested change: a family of an area, the wording used and its parameters."""

    area: str
    family: str
    template: str
    params: dict[str, Any]


@dataclass(frozen=True)
class Task:
    """What an episode is asked to do: one change, or several asked together in one prompt."""

    id: str
    tier: Tier
    split: Split
    prompt: str
    changes: tuple[Change, ...]

    @property
    def areas(self) -> list[str]:
        """The areas whose probes grade this task: those of its changes, and the areas they guard."""
        own = {c.area for c in self.changes}
        return sorted(own.union(*(_areas[a].guards for a in own)))

    def to_json(self) -> dict[str, Any]:
        return dataclasses.asdict(self)

    @staticmethod
    def from_json(d: dict[str, Any] | str) -> Task:
        """A task from ``to_json`` output, or from a generated row that holds it under ``task``; either as JSON
        text or as a dict."""
        if isinstance(d, str):
            d = json.loads(d)
        if "task" in d:
            return Task.from_json(d["task"])
        return Task(**{**d, "changes": tuple(Change(**c) for c in d["changes"])})


@dataclass(frozen=True)
class Check:
    """One requirement of a task, judged on measurements. ``ok`` None means it could not be measured."""

    name: str
    ok: bool | None
    expected: Any = None
    got: Any = None


@dataclass
class Area:
    """A task area: its probe script, how raw probe output becomes summary keys, and what counts as a change."""

    name: str
    probe: Path
    summarize: Callable[[dict[str, Any]], dict[str, Any]]
    # Failed checks for each summary value outside the touched set that differs from the base game's.
    collateral: Callable[[dict[str, Any], dict[str, Any], set[str]], list[Check]]
    # Raises if the unchanged game's summary differs from what the area's prompts assume (e.g. "twice as fast").
    verify_base: Callable[[dict[str, Any]], None] | None = None
    families: dict[str, type[Family]] = field(default_factory=dict)
    # Other areas whose every measurement a task of this area must leave as it was (their probes run too).
    guards: tuple[str, ...] = ()
    # Whether any unrequested change fails the task (score 0) instead of halving its score.
    collateral_gates: bool = False
    # The sprites the task's new monster or weapon draws, from the area's raw probe output: ``{"subject": "monster"
    # or "weapon", "rows": [...]}``, each row as the probe printed it (``SpriteRow.from_probe`` reads it); None where
    # the area draws nothing new or the probe could not read them.
    sprites: Callable[[dict[str, Any]], dict[str, Any] | None] | None = None


class Family:
    """Base for a task family. Subclasses set the class attributes and implement the four methods."""

    area: ClassVar[str]
    name: ClassVar[str]
    tier: ClassVar[Tier]
    split: ClassVar[Split] = "train"  # "eval" keeps the whole family out of training
    templates: ClassVar[tuple[Template, ...]]
    draws: ClassVar[bool] = False  # its checks measure what the game draws, so grading needs pygame
    showcase: ClassVar[dict[str, Any]] = {}  # params for the family's saved playable game, over a sample
    sampled: ClassVar[bool] = True  # False: tasks come from hand-written prompts, so no sample() or reference()

    def sample(self, rng: random.Random) -> dict[str, Any]:
        raise NotImplementedError

    def checks(self, p: dict[str, Any], m: dict[str, Any], base: dict[str, Any]) -> list[Check]:
        """Judge summary measurements ``m`` (``base``: the unchanged game's) against parameters ``p``."""
        raise NotImplementedError

    def touches(self, p: dict[str, Any]) -> set[str]:
        """Summary keys this task may legitimately change; every other key must match the base game."""
        raise NotImplementedError

    def reference(self, p: dict[str, Any], files: Files) -> Files:
        """A correct solution: the changed files (workspace paths to new text)."""
        raise NotImplementedError

    def requires_pygame(self, p: dict[str, Any]) -> bool:
        """Whether grading this task measures what the game draws (and so needs pygame where it runs)."""
        return self.draws

    def allowed_test_failures(self, p: dict[str, Any]) -> set[str]:
        """Original tests (``file::name``) that encode behaviour this task is asked to change."""
        return set()


_areas: dict[str, Area] = {}


def register_area(area: Area) -> Area:
    if area.name in _areas:
        raise ValueError(f"task area {area.name!r} is registered twice")
    _areas[area.name] = area
    return area


def get_area(name: str) -> Area:
    return _areas[name]


def registered_areas() -> Mapping[str, Area]:
    """Every registered area by name, read-only."""
    return MappingProxyType(_areas)


def register_family(cls: type[Family]) -> type[Family]:
    area = _areas.get(cls.area)
    if area is None:
        raise ValueError(f"{cls.__name__} names area {cls.area!r}, which register_area has not seen")
    if cls.name in area.families:
        raise ValueError(f"family {cls.area}/{cls.name} is registered twice")
    area.families[cls.name] = cls
    return cls


def get_family(area: str, name: str) -> Family:
    return _areas[area].families[name]()


TIERS: tuple[Tier, ...] = ("easy", "medium", "hard")


def _task_id(changes: tuple[Change, ...]) -> str:
    key = json.dumps([[c.family, c.template, c.params] for c in changes], sort_keys=True)
    head = changes[0] if len(changes) == 1 else Change(changes[0].area, "+".join(c.family for c in changes), "", {})
    return f"{head.area}-{head.family}-{hashlib.sha1(key.encode()).hexdigest()[:10]}"


def build_task(
    family: Family, rng: random.Random, template: Template | None = None, params: dict[str, Any] | None = None
) -> Task:
    """A task from ``family`` with sampled parameters (``params`` overriding them) and a wording (random among
    the family's if not given)."""
    params = {**family.sample(rng), **(params or {})}
    template = template or rng.choice(family.templates)
    split: Split = "eval" if "eval" in (family.split, template.split) else "train"
    changes = (Change(family.area, family.name, template.id, params),)
    return Task(id=_task_id(changes), tier=family.tier, split=split, prompt=template.text(params), changes=changes)


def combine(tasks: list[Task]) -> Task:
    """One task asking for every change of ``tasks`` at once: their requests as a list, closed by ``KEEP`` once.
    Its tier is the hardest part's; it is an eval task if any part is."""
    parts = [t.prompt.removesuffix(KEEP).strip() for t in tasks]
    changes = tuple(c for t in tasks for c in t.changes)
    return Task(
        id=_task_id(changes),
        tier=max((t.tier for t in tasks), key=TIERS.index),
        split="eval" if any(t.split == "eval" for t in tasks) else "train",
        prompt="Make these changes to the game:\n" + "".join(f"- {p}\n" for p in parts) + "\n" + KEEP.strip(),
        changes=changes,
    )
