"""Task families for post-training on the dungeon game: what a task is, how a family is declared, and the registry.

A *task area* (weapons, monsters, sprites, ...) is a package beside this module with a ``probe.py`` that runs
inside a game workspace and prints raw measurements, and a module of ``Family`` subclasses registered with
``register_family``. A family samples parameters, words them as a prompt, checks a workspace's measurements
against them, names which summary measurements it may change, and carries a reference solution that the
self-test proves scores 1.0. Adding a family touches only its own area.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import random
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, ClassVar, Literal

Split = Literal["train", "eval"]
Tier = Literal["easy", "medium", "hard"]
Files = dict[str, str]  # workspace path -> text, e.g. "src/dungeon/config.py"


@dataclass(frozen=True)
class Template:
    """One wording of a family's request. ``split`` keeps eval wordings out of training."""

    id: str
    text: Callable[[dict[str, Any]], str]
    split: Split = "train"


@dataclass(frozen=True)
class Task:
    id: str
    area: str
    family: str
    tier: Tier
    split: Split
    template: str
    params: dict[str, Any]
    prompt: str

    def to_json(self) -> dict[str, Any]:
        return dataclasses.asdict(self)

    @staticmethod
    def from_json(d: dict[str, Any]) -> Task:
        return Task(**d)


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


class Family:
    """Base for a task family. Subclasses set the class attributes and implement the four methods."""

    area: ClassVar[str]
    name: ClassVar[str]
    tier: ClassVar[Tier]
    split: ClassVar[Split] = "train"  # "eval" keeps the whole family out of training
    templates: ClassVar[tuple[Template, ...]]
    draws: ClassVar[bool] = False  # its checks measure what the game draws, so grading needs pygame
    showcase: ClassVar[dict[str, Any]] = {}  # params for the family's saved playable game, over a sample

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


AREAS: dict[str, Area] = {}


def register_area(area: Area) -> Area:
    if area.name in AREAS:
        raise ValueError(f"task area {area.name!r} is registered twice")
    AREAS[area.name] = area
    return area


def register_family(cls: type[Family]) -> type[Family]:
    area = AREAS.get(cls.area)
    if area is None:
        raise ValueError(f"{cls.__name__} names area {cls.area!r}, which register_area has not seen")
    if cls.name in area.families:
        raise ValueError(f"family {cls.area}/{cls.name} is registered twice")
    area.families[cls.name] = cls
    return cls


def get_family(area: str, name: str) -> Family:
    return AREAS[area].families[name]()


def build_task(
    family: Family, rng: random.Random, template: Template | None = None, params: dict[str, Any] | None = None
) -> Task:
    """A task from ``family`` with sampled parameters (``params`` overriding them) and a wording (random among
    the family's if not given)."""
    params = {**family.sample(rng), **(params or {})}
    template = template or rng.choice(family.templates)
    split: Split = "eval" if "eval" in (family.split, template.split) else "train"
    digest = hashlib.sha1(json.dumps([family.name, template.id, params], sort_keys=True).encode()).hexdigest()
    return Task(
        id=f"{family.area}-{family.name}-{digest[:10]}",
        area=family.area,
        family=family.name,
        tier=family.tier,
        split=split,
        template=template.id,
        params=params,
        prompt=template.text(params),
    )
