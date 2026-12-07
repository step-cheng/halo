"""What a task variant is: how it samples parameters, words the request, and changes the expected "
"game."""

from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any

from dungeon.config import GameConfig, MonsterConfig

Params = dict[str, Any]


@dataclass(frozen=True)
class Variant:
    """One kind of change. ``apply`` is the config part of the reference solution (identity when the
    change needs code); ``overrides`` sets fingerprint keys a config cannot express; ``target``
    names what the change touches, so two changes in one task never touch the same thing;
    ``invalidates`` lists the game's own tests (pytest node ids) that pin the behaviour the change
    asks to alter, which the grader leaves out for this task."""

    family: str
    name: str
    sample: Callable[[random.Random], Params]
    describe: Callable[[Params, random.Random], str]
    target: Callable[[Params], str]
    apply: Callable[[GameConfig, Params], GameConfig] = lambda cfg, _params: cfg
    overrides: Callable[[GameConfig, Params], dict[str, Any]] = lambda _cfg, _params: {}
    needs_code: bool = False
    invalidates: tuple[str, ...] = ()

    @property
    def key(self) -> str:
        return f"{self.family}.{self.name}"


def with_monster(cfg: GameConfig, kind: str, **changes: Any) -> GameConfig:
    """``cfg`` with fields of monster ``kind`` replaced."""
    return replace(
        cfg, monsters=tuple(replace(m, **changes) if m.kind == kind else m for m in cfg.monsters)
    )


def with_attack(cfg: GameConfig, kind: str, **changes: Any) -> GameConfig:
    """``cfg`` with fields of monster ``kind``'s attack config replaced."""
    mcfg: MonsterConfig = cfg.monster(kind)
    return with_monster(cfg, kind, attack=replace(mcfg.attack, **changes))


def seconds(value: float) -> str:
    """A duration as people write it: 0.5 s -> '0.5 seconds', 1 s -> '1 second'."""
    text = f"{value:.3f}".rstrip("0").rstrip(".")
    return f"{text} second" + ("" if text == "1" else "s")


def number(value: float) -> str:
    """A number without trailing zeros: 3.0 -> '3', 2.5 -> '2.5'."""
    return f"{value:.3f}".rstrip("0").rstrip(".")


RELATIVE_WORDS = {
    0.5: "half as long",
    2.0: "twice as long",
    1.5: "50% longer",
    0.75: "25% shorter",
}
