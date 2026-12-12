"""Sprite code run the way the judges see it: one sheet row per entry of its views' ``SPRITES``.

Sprite code is a module in the game's asset format: palettes, grids, one ``MonsterView`` subclass with
``SPRITES``, ``ANCHOR`` and ``POOF_COLOR``, and any ``ProjectileView`` subclasses with ``SPRITES`` and
``PUFF_COLOR``. Importing this module puts the game's ``src`` and ``tools`` on ``sys.path``.
"""

from __future__ import annotations

import signal
import sys
import types
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

GAME = Path(__file__).resolve().parents[1] / "game"
sys.path[:0] = [str(GAME / "src"), str(GAME / "tools")]
from dungeon.render.assets.base import MonsterView, ProjectileView  # noqa: E402
from dungeon.render.pixels import SpriteSpec, grid_pixels  # noqa: E402

EXEC_SECONDS = 10


class Rejected(Exception):
    """Sprite code the game could not draw; ``reason`` is a short code for a summary."""

    def __init__(self, reason: str, detail: str) -> None:
        super().__init__(f"{reason}: {detail}")
        self.reason = reason


@dataclass(frozen=True)
class Row:
    """One entry of a view's ``SPRITES``: a row of a sheet, its frames side by side."""

    name: str  # the entry's key
    role: Literal["monster", "projectile"]
    frames: list  # each frame's RGBA pixel rows


def _timeout(signum: int, frame: object) -> None:
    raise TimeoutError(f"ran longer than {EXEC_SECONDS}s")


def _execute(code: str, name: str) -> dict:
    """Run ``code`` as module ``name`` and return its namespace."""
    module = types.ModuleType(name)
    sys.modules[name] = module  # dataclasses and class bodies look their module up while it runs
    previous = signal.signal(signal.SIGALRM, _timeout)
    signal.alarm(EXEC_SECONDS)
    try:
        exec(compile(code, f"<{name}>", "exec"), module.__dict__)  # noqa: S102 (sprite code is the input)
    except Exception as err:
        raise Rejected("runtime", f"{type(err).__name__}: {err}") from None
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous)
        sys.modules.pop(name, None)
    return module.__dict__


def _is_color(value: object, channels: int) -> bool:
    return (
        isinstance(value, tuple)
        and len(value) == channels
        and all(isinstance(c, int) and 0 <= c <= 255 for c in value)
    )


def _check_view(view: type, color_attr: str) -> None:
    """Raise Rejected unless ``view`` sets ``SPRITES`` and ``color_attr`` in the shapes the game reads."""
    missing = [a for a in ("SPRITES", color_attr) if a not in vars(view)]
    if missing:
        raise Rejected("view_attrs", f"{view.__name__} does not set {', '.join(missing)}")
    sprites = view.SPRITES
    if not isinstance(sprites, dict) or not sprites:
        raise Rejected("view_attrs", f"{view.__name__}.SPRITES is not a non-empty dict")
    if not _is_color(getattr(view, color_attr), 3):
        raise Rejected("view_attrs", f"{view.__name__}.{color_attr} is not an (r, g, b) tuple")
    for name, spec in sprites.items():
        if not isinstance(name, str) or not isinstance(spec, SpriteSpec):
            raise Rejected("sprite_spec", f"{view.__name__}.SPRITES[{name!r}] is not a SpriteSpec")
        frames = spec.frames
        if not isinstance(frames, tuple | list) or not frames:
            raise Rejected("sprite_spec", f"{name}: frames is not a non-empty tuple of grids")
        for i, grid in enumerate(frames):
            if not isinstance(grid, tuple | list) or not grid or not all(isinstance(r, str) for r in grid):
                raise Rejected("sprite_spec", f"{name}[{i}] is not a grid (a tuple of strings)")
            if not any(ch != "." for row in grid for ch in row):
                raise Rejected("empty_sprite", f"{name}[{i}] has no filled pixel")
        if not isinstance(spec.palette, dict) or not spec.palette:
            raise Rejected("palette", f"{name}: palette is not a non-empty dict")
        for key, color in spec.palette.items():
            if not isinstance(key, str) or len(key) != 1 or key == ".":
                raise Rejected("palette", f"{name}: palette key {key!r} is not one character other than '.'")
            if not _is_color(color, 4):
                raise Rejected("palette", f"{name}: palette {key!r} is {color!r}, not an (r, g, b, a) tuple")


def _views(namespace: dict, module: str) -> tuple[type, list[type]]:
    """The module's one monster view and its projectile views, each checked."""
    classes = [v for v in namespace.values() if isinstance(v, type) and v.__module__ == module]
    monsters = [c for c in classes if issubclass(c, MonsterView)]
    projectiles = [c for c in classes if issubclass(c, ProjectileView)]
    if len(monsters) != 1:
        raise Rejected("monster_view", f"{len(monsters)} MonsterView subclasses, expected 1")
    monster = monsters[0]
    _check_view(monster, "POOF_COLOR")
    anchor = vars(monster).get("ANCHOR")
    if not (isinstance(anchor, tuple) and len(anchor) == 2 and all(isinstance(v, int) for v in anchor)):
        raise Rejected("view_attrs", f"{monster.__name__}.ANCHOR is not an (x, y) tuple of ints")
    for view in projectiles:
        _check_view(view, "PUFF_COLOR")
    return monster, projectiles


def load_rows(code: str, module: str) -> list[Row]:
    """The sheet rows of sprite code run as ``module``: the monster's ``SPRITES`` in order, then each
    projectile's; raises ``Rejected`` if the game could not draw them."""
    monster, projectiles = _views(_execute(code, module), module)
    rows = []
    for view, role in ((monster, "monster"), *((p, "projectile") for p in projectiles)):
        for name, spec in view.SPRITES.items():
            try:
                frames = [
                    grid_pixels(tuple(g), spec.palette, f"{name}[{i}]", spec.outline)
                    for i, g in enumerate(spec.frames)
                ]
            except ValueError as err:  # rows of unequal width, a letter missing from the palette
                raise Rejected("grid", str(err)) from None
            rows.append(Row(name, role, frames))
    return rows
