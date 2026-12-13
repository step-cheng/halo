"""Helpers for probes, the scripts that run inside a game workspace and measure what the edited game does. Copied
beside an area's ``probe.py`` at grading, so it imports only the standard library, the game's ``dungeon`` package and
optionally pygame, and it reaches the game only through the surface its tests use."""

from __future__ import annotations

import ast
import builtins
import colorsys
import dataclasses
import json
import math
import os
import random
import string
import sys
import traceback
from collections.abc import Callable
from pathlib import Path
from typing import Any

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

from dungeon.config import DEFAULT_CONFIG, GameConfig  # noqa: E402
from dungeon.geometry import Vec2  # noqa: E402
from dungeon.input import InputState  # noqa: E402
from dungeon.render.pixels import grid_pixels  # noqa: E402
from dungeon.sim.ai.registry import brain_for  # noqa: E402
from dungeon.sim.state import GameState, Monster  # noqa: E402
from dungeon.sim.world import World  # noqa: E402

DT = DEFAULT_CONFIG.sim.dt
SHIPPED_PROJECTILES = ("bullet", "arrow")  # a new monster or weapon firing these drew none of them
# One character per distinct colour of a sprite, for its frames' lines in the ``sprites`` measurement.
PIXEL_KEYS = string.digits + string.ascii_letters + "!#$%&()*+,-./:;<=>?@[]^_{|}~"


# --------------------------------------------------------------------------- running scenes
def run_sections(sections: dict[str, Callable[[], Any]], nonce: str, only: list[str] | None = None) -> None:
    """Run each section, catching its errors, and print ``nonce`` followed by one JSON object as the last line."""
    out: dict[str, Any] = {}
    for name, fn in sections.items():
        if only and name not in only:
            continue
        try:
            out[name] = fn()
        except BaseException as e:  # noqa: BLE001 - a probe must survive any patch
            out[name] = {"error": f"{type(e).__name__}: {e}", "tb": traceback.format_exc()[-1500:]}
    sys.stdout.write("\n" + nonce + json.dumps(out, default=_json_default) + "\n")


def _json_default(x: Any) -> Any:
    if isinstance(x, float) and math.isinf(x):
        return "inf"
    return repr(x)


def event_name(e: object) -> str:
    return type(e).__name__


# --------------------------------------------------------------------------- building states
def tough(cfg: GameConfig = DEFAULT_CONFIG, hp: int = 10_000) -> GameConfig:
    """The config with an all-but-unkillable hero, so a probe never ends in Game Over."""
    return dataclasses.replace(cfg, hero=dataclasses.replace(cfg.hero, hp=hp))


def frozen(cfg: GameConfig) -> GameConfig:
    """Every monster type with speed 0: passive targets that stay where they are put (knockback still moves them)."""
    return dataclasses.replace(cfg, monsters=tuple(dataclasses.replace(m, speed=0.0) for m in cfg.monsters))


def replace_field(cfg: GameConfig, section: str, **values: Any) -> GameConfig:
    """``cfg`` with ``section``'s fields replaced where the section and fields still exist; unchanged otherwise."""
    sub = getattr(cfg, section, None)
    if sub is None or not dataclasses.is_dataclass(sub):
        return cfg
    names = {f.name for f in dataclasses.fields(sub)}
    kept = {k: v for k, v in values.items() if k in names}
    return dataclasses.replace(cfg, **{section: dataclasses.replace(sub, **kept)}) if kept else cfg


def empty_scene(cfg: GameConfig, hero_pos: Vec2, seed: int = 0) -> tuple[World, GameState]:
    """No monsters but a far, passive troll in the top-left corner (keeps the game from ending in Victory)."""
    world = World(cfg)
    state = world.reset(seed)
    state.monsters = []
    state.projectiles = []
    state.hero.pos = hero_pos
    add_monster(state, cfg, "troll", Vec2(40, 40), hp=1_000_000)
    return world, state


def add_monster(state: GameState, cfg: GameConfig, kind: str, pos: Vec2, hp: int | None = None) -> Monster:
    """A monster of ``kind`` at ``pos`` that never attacks (initialised by its brain)."""
    mcfg = cfg.monster(kind)
    m = Monster(id=state.new_id(), kind=kind, pos=pos, hp=mcfg.hp if hp is None else hp)
    brain_for(kind).on_spawn(m, mcfg, state.rng)
    m.attack_cooldown = 1e9
    state.monsters.append(m)
    state.monsters.sort(key=lambda x: x.id)
    return m


def remove_walls(state: GameState) -> None:
    """Let projectiles fly forever: a room with its floor but no walls or pillars."""
    room = state.room
    state.room = type(room)(floor=room.floor, walls=(), pillars=())


def is_hero_projectile(p: object) -> bool:
    team = getattr(p, "team", None)
    return getattr(team, "name", None) == "HERO" or getattr(p, "source_kind", None) == "hero"


def hero_projectiles(state: GameState) -> list[Any]:
    return [p for p in state.projectiles if is_hero_projectile(p)]


def aim_at(point: Vec2, **kw: Any) -> InputState:
    return InputState(aim=point, **kw)


# --------------------------------------------------------------------------- what a view draws (no pygame)
@dataclasses.dataclass(frozen=True)
class Drawn:
    """One sprite a view asked the canvas to draw."""

    name: str
    index: int
    grid: tuple[str, ...]
    flip: bool = False
    white: bool = False
    red: bool = False


class FakeVariants:
    """Stands in for one frame's pygame surfaces: whatever variant the view picks becomes a ``Drawn``."""

    def __init__(self, name: str, index: int, grid: tuple[str, ...]) -> None:
        self.name, self.index, self.grid = name, index, grid

    def pick(self, flip: bool, white: bool = False, red: bool = False) -> Drawn:
        return Drawn(self.name, self.index, self.grid, flip, white, red)

    def __getattr__(self, attr: str) -> Drawn:  # normal, flipped, white, red, ...
        return Drawn(
            self.name, self.index, self.grid, "flipped" in attr, attr.startswith("white"), attr.startswith("red")
        )


class FakeCanvas:
    """Records each sprite blitted with where its anchor lands, and the box of each filled circle and square;
    every other drawing call (lines, single pixels, outlines) does nothing."""

    def __init__(self) -> None:
        self.blits: list[tuple[Drawn, Vec2, tuple[float, float]]] = []
        self.shapes: list[list[float]] = []  # [left, top, right, bottom] in room pixels

    def circle(self, color: Any, center: Vec2, radius: int, width: int = 0) -> None:
        if width == 0 and radius > 0:  # a radius-r disc covers 2r pixels across
            cx, cy = round(center.x), round(center.y)
            self.shapes.append([cx - radius, cy - radius, cx + radius, cy + radius])

    def fill(self, color: Any, pos: Vec2, size: int) -> None:
        x, y = round(pos.x), round(pos.y)
        self.shapes.append([x, y, x + size, y + size])

    def blit(self, sprite: Any, pos: Vec2, anchor: tuple[int, int]) -> None:
        if isinstance(sprite, Drawn):
            self.blits.append((sprite, pos, anchor))

    def blit_centered(self, sprite: Any, pos: Vec2) -> None:
        if isinstance(sprite, Drawn):
            self.blits.append((sprite, pos, (len(sprite.grid[0]) // 2, len(sprite.grid) // 2)))

    def blit_rotated(self, sprite: Any, pos: Vec2, angle: float, **kw: Any) -> None:
        self.blit_centered(sprite, pos)

    def __getattr__(self, attr: str) -> Any:
        return lambda *a, **kw: None


def fake_frames(view_cls: Any) -> dict[str, tuple[FakeVariants, ...]]:
    return {
        name: tuple(FakeVariants(name, i, tuple(g)) for i, g in enumerate(spec.frames))
        for name, spec in view_cls.SPRITES.items()
    }


def painted(drawn: Drawn, pos: Vec2, anchor: tuple[float, float]) -> list[float] | None:
    """[left, top, right, bottom] of the coloured pixels of a blit, relative to ``pos``."""
    width = len(drawn.grid[0])
    xs = [width - 1 - x if drawn.flip else x for row in drawn.grid for x, ch in enumerate(row) if ch != "."]
    ys = [y for y, row in enumerate(drawn.grid) if row.strip(".")]
    if not xs:
        return None
    ox, oy = round(pos.x) - anchor[0] - pos.x, round(pos.y) - anchor[1] - pos.y
    return [min(xs) + ox, min(ys) + oy, max(xs) + 1 + ox, max(ys) + 1 + oy]


def drawn_extent(canvas: FakeCanvas) -> dict[str, float] | None:
    """The width and height of everything solid ``canvas`` was asked to draw, or None when it drew nothing."""
    boxes = [b for b in (painted(d, pos, a) for d, pos, a in canvas.blits) if b]
    boxes += canvas.shapes
    if not boxes:
        return None
    return {
        "width": max(b[2] for b in boxes) - min(b[0] for b in boxes),
        "height": max(b[3] for b in boxes) - min(b[1] for b in boxes),
    }


def sprite_rows(views: list[tuple[str, Any]]) -> list[dict[str, Any]]:
    """What the sprite judges see of ``views``, (role, view class) pairs: each view's ``SPRITES`` in order, each
    frame drawn as the game draws it (outline included) and written as lines of keys into the sprite's
    ``palette`` of RGBA hex colours."""
    rows = []
    for role, view in views:
        for name, spec in view.SPRITES.items():
            keys: dict[tuple[int, ...], str] = {}
            frames = []
            for i, grid in enumerate(spec.frames):
                lines = []
                for pixel_row in grid_pixels(tuple(grid), spec.palette, f"{name}[{i}]", spec.outline):
                    for px in pixel_row:
                        if px not in keys:
                            if len(keys) == len(PIXEL_KEYS):
                                raise ValueError(f"{name} has more than {len(PIXEL_KEYS)} colours")
                            keys[px] = PIXEL_KEYS[len(keys)]
                    lines.append("".join(keys[px] for px in pixel_row))
                frames.append(lines)
            palette = {key: bytes(px).hex() for px, key in keys.items()}
            rows.append({"name": name, "role": role, "palette": palette, "frames": frames})
    return rows


# --------------------------------------------------------------------------- rendering
_PG: Any = None


def pygame_or_none() -> Any:
    """The pygame module set up for headless drawing, or None when it is not installed."""
    global _PG
    if _PG is not None:
        return _PG
    try:
        import pygame  # noqa: PLC0415 - optional: headless grading without pygame skips the visual checks
    except ImportError:
        return None
    pygame.init()
    if pygame.display.get_surface() is None:
        pygame.display.set_mode((1, 1))
    _PG = pygame
    return pygame


def build_renderer(cfg: GameConfig) -> Any:
    """A Renderer with the camera pinned (no shake or kick), so two draws of one state match pixel for pixel."""
    from dungeon.render.renderer import Renderer  # noqa: PLC0415 - imports pygame

    r = Renderer(cfg)
    r.effects.camera_offset = lambda: Vec2(0.0, 0.0)  # type: ignore[method-assign]
    return r


def draw(renderer: Any, state: GameState, seed: int = 1) -> Any:
    """Draw ``state`` and return a copy of the frame; the visual RNG is reseeded so torches flicker the same."""
    renderer.rng.seed(seed)
    renderer.draw(state)
    return renderer.surface.copy()


def diff_points(a: Any, b: Any, box: tuple[int, int, int, int], threshold: int = 24) -> list[tuple[int, int]]:
    """Pixels inside ``box`` (x0, y0, x1, y1) where frames ``a`` and ``b`` differ by more than ``threshold`` in
    some channel."""
    pygame = pygame_or_none()
    up = a.copy()
    up.blit(b, (0, 0), special_flags=pygame.BLEND_SUB)
    down = b.copy()
    down.blit(a, (0, 0), special_flags=pygame.BLEND_SUB)
    up.blit(down, (0, 0), special_flags=pygame.BLEND_ADD)
    same = pygame.mask.from_threshold(up, (0, 0, 0, 255), (threshold + 1, threshold + 1, threshold + 1, 255))
    same.invert()
    w, h = a.get_size()
    x0, y0, x1, y1 = max(0, box[0]), max(0, box[1]), min(w, box[2]), min(h, box[3])
    out = []
    for r in same.get_bounding_rects():
        for y in range(max(r.top, y0), min(r.bottom, y1)):
            for x in range(max(r.left, x0), min(r.right, x1)):
                if same.get_at((x, y)):
                    out.append((x, y))
    return out


def hue_deg(rgb: tuple[int, int, int]) -> tuple[float, float, float]:
    """(hue in degrees, saturation, value) of an RGB colour."""
    h, s, v = colorsys.rgb_to_hsv(rgb[0] / 255, rgb[1] / 255, rgb[2] / 255)
    return h * 360.0, s, v


def render_smoke(cfg: GameConfig = DEFAULT_CONFIG, frames: int = 600) -> dict[str, Any]:
    """Play the real app headless for ``frames`` frames on two seeds, moving, rolling, firing and reloading,
    with the debug overlay on half the time. Raises whatever the game raises."""
    pygame = pygame_or_none()
    if pygame is None:
        return {"skipped": "pygame is not installed"}
    from dungeon.app import App  # noqa: PLC0415 - imports pygame

    rng = random.Random(1)
    done = 0
    for seed in (3, 7):
        app = App(config=cfg, seed=seed)
        app.frame(1 / 60)
        app.start_game()
        for i in range(frames):
            app.renderer.debug = (i // 150) % 2 == 1
            ms = app.state.monsters
            inp = InputState(
                move=Vec2(rng.uniform(-1, 1), rng.uniform(-1, 1)),
                aim=ms[i % len(ms)].pos if ms else Vec2(240, 0),
                fire=i % 40 < 30,
                roll_pressed=i % 90 == 0,
                reload_pressed=i % 170 == 0,
            )
            app.frame(1 / 60, scripted=inp)
            done += 1
    return {"frames": done}


MODULE_NAMES = {
    "__file__", "__name__", "__doc__", "__spec__", "__loader__", "__package__", "__builtins__", "__path__",
    "__annotations__", "__dict__", "__module__", "__qualname__", "__class__",
}  # fmt: skip
TYPE_PARAMS = tuple(getattr(ast, n) for n in ("TypeVar", "ParamSpec", "TypeVarTuple") if hasattr(ast, n))


def undefined_names(src: str = "src") -> dict[str, list[str]]:
    """Names each module under ``src`` reads but never binds anywhere and Python does not provide: a NameError
    waiting on a path no test reached (a deleted import, a typo). Per file, sorted; files without any are left out,
    and so are files with a star import, whose names cannot be known without importing them."""
    found: dict[str, list[str]] = {}
    for path in sorted(Path(src).rglob("*.py")):
        tree = ast.parse(path.read_text(), filename=str(path))
        if any(isinstance(n, ast.ImportFrom) and any(a.name == "*" for a in n.names) for n in ast.walk(tree)):
            continue
        bound = set(MODULE_NAMES) | set(dir(builtins))
        read = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                (read if isinstance(node.ctx, ast.Load) else bound).add(node.id)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                bound.add(node.name)
            elif isinstance(node, ast.arg):
                bound.add(node.arg)
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                bound.update((a.asname or a.name).split(".")[0] for a in node.names)
            elif isinstance(node, ast.ExceptHandler) and node.name:
                bound.add(node.name)
            elif isinstance(node, (ast.Global, ast.Nonlocal)):
                bound.update(node.names)
            elif isinstance(node, (ast.MatchAs, ast.MatchStar, *TYPE_PARAMS)) and node.name:
                bound.add(node.name)
        missing = sorted(read - bound)
        if missing:
            found[path.as_posix()] = missing
    return found


class _Keys:
    """Stands in for ``pygame.key.get_pressed()``: True for the keys in ``held``."""

    def __init__(self, held: set[int]) -> None:
        self.held = held

    def __getitem__(self, key: int) -> bool:
        return key in self.held


class Player:
    """Plays the real app headless, as a person would: fakes the mouse and keyboard state the app reads and sends
    it key presses, one 60 Hz frame at a time. Use as a context manager; it puts pygame's input functions back."""

    def __init__(self, cfg: GameConfig, seed: int = 0) -> None:
        from dungeon.app import App  # noqa: PLC0415 - imports pygame

        self.pygame = pygame_or_none()
        self.app = App(config=cfg, seed=seed)
        self.app.frame(1 / 60)
        self.app.start_game()
        self.fire = False
        self.held: set[int] = set()
        self.aim = Vec2(0.0, 0.0)

    def __enter__(self) -> Player:
        pg = self.pygame
        self._saved = (pg.mouse.get_pressed, pg.mouse.get_pos, pg.key.get_pressed)
        pg.mouse.get_pressed = lambda *a, **k: (self.fire, False, False)
        pg.mouse.get_pos = self._mouse_pos
        pg.key.get_pressed = lambda: _Keys(self.held)
        return self

    def __exit__(self, *exc: object) -> None:
        pg = self.pygame
        pg.mouse.get_pressed, pg.mouse.get_pos, pg.key.get_pressed = self._saved

    @property
    def state(self) -> GameState:
        return self.app.state

    def _mouse_pos(self) -> tuple[int, int]:
        """Window pixels of the logical aim point, by inverting the app's own window-to-logical mapping."""
        origin, step = self.app.window_to_logical(0, 0), self.app.window_to_logical(1, 0)
        scale = 1.0 / (step.x - origin.x)
        return round((self.aim.x - origin.x) * scale), round((self.aim.y - origin.y) * scale)

    def frame(self, n: int = 1) -> None:
        for _ in range(n):
            self.app.frame(1 / 60)

    def press(self, key: int) -> None:
        """A key pressed for one frame and released, as both an event and held-key state."""
        pg = self.pygame
        self.held.add(key)
        self.app.handle_event(pg.event.Event(pg.KEYDOWN, key=key, mod=0, unicode="", scancode=0))
        self.frame()
        self.held.discard(key)
        self.app.handle_event(pg.event.Event(pg.KEYUP, key=key, mod=0, unicode="", scancode=0))
