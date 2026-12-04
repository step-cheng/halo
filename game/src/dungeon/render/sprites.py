"""Original pixel art, defined as character grids plus palettes, built into Surfaces.

Each grid is a list of equal-length strings; ``.`` is transparent and every other
character must be in the sprite's palette. Characters get a 1-px dark outline
added automatically at load time. Every sprite is validated when it is built.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import pygame

RGBA = tuple[int, int, int, int]
Grid = tuple[str, ...]

OUTLINE: RGBA = (14, 12, 20, 255)
FLASH_WHITE: RGBA = (255, 255, 255, 255)
TELEGRAPH_RED: RGBA = (235, 40, 40, 255)


def _mirror(grid: Grid) -> Grid:
    return tuple(row[::-1] for row in grid)


# --------------------------------------------------------------------- hero
HERO_PALETTE: dict[str, RGBA] = {
    "w": (226, 228, 222, 255),  # body
    "h": (244, 238, 222, 255),  # head
    "s": (150, 156, 170, 255),  # shading
}

_HERO_TOP: Grid = (
    "................",
    "......hhhh......",
    ".....hhhhhh.....",
    ".....hhhhhh.....",
    ".....hhhhhh.....",
    "......hhhh......",
    ".......ww.......",
    ".....wwwwww.....",
    "....w..ww..w....",
    "...w...ww...w...",
    ".......ww.......",
)

HERO_IDLE: Grid = (
    *_HERO_TOP,
    "......wsww......",
    ".....ww..ww.....",
    ".....w....w.....",
    "....ww....ww....",
    "................",
)

_HERO_STRIDE: Grid = (
    *_HERO_TOP,
    "......wsww......",
    ".....ww..ww.....",
    "....ww....ww....",
    "...ww......ww...",
    "................",
)

_HERO_PASS: Grid = (
    *_HERO_TOP,
    "......wsww......",
    ".......ww.w.....",
    ".......w...w....",
    "......ww..ww....",
    "................",
)

HERO_WALK: tuple[Grid, ...] = (_HERO_STRIDE, _HERO_PASS, _HERO_STRIDE, _mirror(_HERO_PASS))

_BALL_ROWS = (
    "................",
    "................",
    "................",
    "................",
    "......wwww......",
    "....wwwwwwww....",
    "...wwwwwwwwww...",
    "...wwwwwwwwww...",
    "..wwwwwwwwwwww..",
    "..wwwwwwwwwwww..",
    "..wwwwwwwwwwww..",
    "..wwwwwwwwwwww..",
    "...wwwwwwwwww...",
    "...wwwwwwwwww...",
    "....wwwwwwww....",
    "......wwww......",
)


def _ball(marks: list[tuple[int, int, str]]) -> Grid:
    rows = [list(r) for r in _BALL_ROWS]
    for x, y, ch in marks:
        rows[y][x] = ch
    return tuple("".join(r) for r in rows)


HERO_ROLL: tuple[Grid, ...] = (
    _ball([(x, 9, "s") for x in range(3, 13)] + [(6, 6, "h"), (7, 6, "h"), (6, 7, "h")]),
    _ball([(4 + i, 13 - i, "s") for i in range(8)] + [(10, 7, "h"), (11, 8, "h"), (10, 8, "h")]),
    _ball([(7, y, "s") for y in range(5, 15)] + [(9, 11, "h"), (10, 11, "h"), (9, 12, "h")]),
)

# ---------------------------------------------------------------------- gun
GUN_PALETTE: dict[str, RGBA] = {
    "g": (120, 128, 146, 255),
    "d": (70, 74, 88, 255),
    "l": (180, 188, 204, 255),
}

GUN: Grid = (
    "lllllllll",
    "gggggggdd",
    "ggd......",
    "gd.......",
)
GUN_PIVOT = (1, 2)  # pixel in the gun grid that sits on the hand

# --------------------------------------------------------------------- wolf
WOLF_PALETTE: dict[str, RGBA] = {
    "g": (128, 134, 146, 255),  # fur
    "d": (88, 92, 104, 255),  # darker fur
    "l": (170, 176, 186, 255),  # light fur
    "e": (238, 206, 90, 255),  # eye
    "t": (245, 245, 240, 255),  # teeth
}

_WOLF_TOP: Grid = (
    "....................",
    "..............d.d...",
    ".............ggggg..",
    "..d..........gggeg..",
    "...d.........gggggg.",
    "....gllllllllgggg...",
    "....ggggggggggggg...",
    "....dggggggggggd....",
    ".....dddddddddd.....",
)

WOLF_RUN: tuple[Grid, ...] = (
    (
        *_WOLF_TOP,
        "....dd......dd......",
        "...dd........dd.....",
        "..dd..........dd....",
        "....................",
        "....................",
    ),
    (
        *_WOLF_TOP,
        ".....dd....dd.......",
        ".....dd....dd.......",
        ".....dd....dd.......",
        "....................",
        "....................",
    ),
)

WOLF_CROUCH: Grid = (
    "....................",
    "....................",
    "....................",
    "..............d.d...",
    ".d...........ggggg..",
    "..dd.........gggeg..",
    "....gllllllllgggggg.",
    "....ggggggggggggg...",
    "....dggggggggggd....",
    ".....dddddddddd.....",
    "....ddd.....ddd.....",
    "....................",
    "....................",
    "....................",
)

WOLF_BITE: Grid = (
    "....................",
    "..............d.d...",
    ".............ggggg..",
    "..d..........gggegg.",
    "...d.........ggggggg",
    "....gllllllllggg.t.t",
    "....gggggggggggg....",
    "....dggggggggggggggg",
    ".....dddddddddd.t.t.",
    "...dd........dd.....",
    "..dd...........dd...",
    "....................",
    "....................",
    "....................",
)

# -------------------------------------------------------------------- troll
TROLL_PALETTE: dict[str, RGBA] = {
    "g": (84, 132, 72, 255),  # skin
    "d": (54, 92, 48, 255),  # dark skin
    "l": (124, 170, 100, 255),  # highlight
    "e": (240, 222, 120, 255),  # eye
    "c": (104, 72, 46, 255),  # loincloth
    "b": (138, 92, 44, 255),  # bow wood
    "s": (214, 208, 190, 255),  # bow string
    "a": (160, 160, 168, 255),  # arrow head
}

_TROLL_HEAD: Grid = (
    "........................",
    "........................",
    "..........gggg..........",
    ".........gggggg.........",
    "........gglggegg........",
    "........gggggggg........",
    ".........gddddg.........",
    "..........gggg..........",
)

_TROLL_BODY: Grid = (
    ".......lllllllll........",
    "......gggggggggggg......",
    ".....gggggggggggggg.....",
    ".....gggggggggggggg.....",
    "....ggg.ggggggggg.gg....",
    "....gg..ggggggggg..gg...",
    "....gg..ggggggggg..gg...",
    "....dd..ccccccccc..dd...",
    ".........ccccccc........",
)


def _with_bow(grid: Grid, bow: list[tuple[int, int, str]]) -> Grid:
    rows = [list(r) for r in grid]
    for x, y, ch in bow:
        rows[y][x] = ch
    return tuple("".join(r) for r in rows)


def _bow_at_side(top: int) -> list[tuple[int, int, str]]:
    """A vertical bow held low on the right side, starting at row ``top``."""
    marks = [(20, top, "b"), (21, top + 1, "b")]
    marks += [(21, y, "b") for y in range(top + 2, top + 8)]
    marks += [(20, top + 9, "b"), (21, top + 8, "b")]
    marks += [(20, y, "s") for y in range(top + 1, top + 9)]
    return marks


_TROLL_LEGS_A: Grid = (
    "........ggg...ggg.......",
    "........ggg...ggg.......",
    ".......ggg.....ggg......",
    ".......dd.......dd......",
    "........................",
    "........................",
    "........................",
)

_TROLL_LEGS_B: Grid = (
    ".........ggg.ggg........",
    ".........ggg.ggg........",
    ".........ggg.ggg........",
    ".........dd...dd........",
    "........................",
    "........................",
    "........................",
)

TROLL_WALK: tuple[Grid, ...] = (
    _with_bow((*_TROLL_HEAD, *_TROLL_BODY, *_TROLL_LEGS_A), _bow_at_side(10)),
    _with_bow((*_TROLL_HEAD, *_TROLL_BODY, *_TROLL_LEGS_B), _bow_at_side(10)),
)

_TROLL_ARMS_UP: Grid = (
    ".......lllllllll........",
    "......gggggggggggggggg..",
    ".....gggggggggggggggg...",
    ".....gggggggggggggg.....",
    "....ggg.ggggggggg.......",
    "....gg..ggggggggg.......",
    "....gg..ggggggggg.......",
    "....dd..ccccccccc.......",
    ".........ccccccc........",
)


def _bow_raised() -> list[tuple[int, int, str]]:
    marks = [(21, 4, "b"), (22, 5, "b")]
    marks += [(22, y, "b") for y in range(6, 12)]
    marks += [(21, 13, "b"), (22, 12, "b")]
    marks += [(21, y, "s") for y in range(5, 13)]
    return marks


def _bow_drawn() -> list[tuple[int, int, str]]:
    marks = [(21, 4, "b"), (22, 5, "b")]
    marks += [(22, y, "b") for y in range(6, 12)]
    marks += [(21, 13, "b"), (22, 12, "b")]
    marks += [(20, 5, "s"), (19, 6, "s"), (18, 7, "s"), (17, 8, "s")]
    marks += [(18, 9, "s"), (19, 10, "s"), (20, 11, "s"), (21, 12, "s")]
    marks += [(x, 8, "c") for x in range(17, 23)] + [(23, 8, "a")]
    return marks


TROLL_BOW_RAISED: Grid = _with_bow((*_TROLL_HEAD, *_TROLL_ARMS_UP, *_TROLL_LEGS_A), _bow_raised())
TROLL_BOW_DRAWN: Grid = _with_bow((*_TROLL_HEAD, *_TROLL_ARMS_UP, *_TROLL_LEGS_A), _bow_drawn())

# -------------------------------------------------------------- projectiles
BULLET_PALETTE: dict[str, RGBA] = {
    "y": (255, 222, 64, 255),
    "w": (255, 255, 236, 255),
}
BULLET: Grid = (".y.", "ywy", ".y.")

ARROW_PALETTE: dict[str, RGBA] = {
    "b": (142, 96, 52, 255),
    "h": (176, 180, 190, 255),
    "f": (214, 208, 196, 255),
}
ARROW: Grid = (
    "f......h.",
    "fbbbbbbhh",
    "f......h.",
)

# ------------------------------------------------------------------- torch
TORCH_PALETTE: dict[str, RGBA] = {
    "y": (255, 230, 120, 255),
    "o": (250, 150, 40, 255),
    "r": (200, 90, 30, 255),
    "b": (90, 60, 40, 255),
}
TORCH: tuple[Grid, ...] = (
    ("..y..", ".yoy.", ".ooo.", "..r..", ".bbb.", "..b..", "..b.."),
    (".y...", ".yo..", ".oor.", "..r..", ".bbb.", "..b..", "..b.."),
    ("...y.", "..oy.", ".roo.", "..r..", ".bbb.", "..b..", "..b.."),
)

# --------------------------------------------------------------- crosshair
CROSSHAIR_PALETTE: dict[str, RGBA] = {"w": (240, 240, 240, 255), "k": (20, 20, 24, 255)}
CROSSHAIR: Grid = (
    "..kwk..",
    "..kwk..",
    "kk...kk",
    "ww...ww",
    "kk...kk",
    "..kwk..",
    "..kwk..",
)


# ------------------------------------------------------------------ building
def validate(grid: Grid, palette: dict[str, RGBA], name: str) -> None:
    """Raise ValueError unless the grid is rectangular and uses only palette chars."""
    if not grid:
        raise ValueError(f"sprite {name!r} is empty")
    width = len(grid[0])
    for y, row in enumerate(grid):
        if len(row) != width:
            raise ValueError(f"sprite {name!r} row {y} has width {len(row)}, expected {width}")
        for ch in row:
            if ch != "." and ch not in palette:
                raise ValueError(f"sprite {name!r} uses {ch!r}, which is not in its palette")


def grid_to_surface(
    grid: Grid, palette: dict[str, RGBA], name: str, outline: bool = False
) -> pygame.Surface:
    """Validate a grid and build a per-pixel-alpha Surface, optionally outlined."""
    validate(grid, palette, name)
    h, w = len(grid), len(grid[0])
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch != ".":
                surf.set_at((x, y), palette[ch])
    if outline:
        for y, row in enumerate(grid):
            for x, ch in enumerate(row):
                if ch != ".":
                    continue
                neighbours = ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
                if any(
                    0 <= nx < w and 0 <= ny < h and grid[ny][nx] != "." for nx, ny in neighbours
                ):
                    surf.set_at((x, y), OUTLINE)
    return surf


def tinted(surf: pygame.Surface, color: RGBA) -> pygame.Surface:
    """A silhouette of ``surf`` filled with ``color`` (alpha preserved)."""
    out = surf.copy()
    out.fill((0, 0, 0, 255), special_flags=pygame.BLEND_RGBA_MULT)
    out.fill((*color[:3], 0), special_flags=pygame.BLEND_RGBA_ADD)
    return out


def red_tinted(surf: pygame.Surface) -> pygame.Surface:
    """``surf`` washed strongly toward telegraph red."""
    out = surf.copy()
    out.fill((255, 110, 110, 255), special_flags=pygame.BLEND_RGBA_MULT)
    out.fill((110, 0, 0, 0), special_flags=pygame.BLEND_RGBA_ADD)
    return out


@dataclass(frozen=True)
class FrameVariants:
    """One animation frame with its precomputed variants."""

    normal: pygame.Surface
    flipped: pygame.Surface
    white: pygame.Surface
    white_flipped: pygame.Surface
    red: pygame.Surface
    red_flipped: pygame.Surface

    def pick(self, flip: bool, white: bool = False, red: bool = False) -> pygame.Surface:
        """The variant for a facing and tint (white wins over red)."""
        if white:
            return self.white_flipped if flip else self.white
        if red:
            return self.red_flipped if flip else self.red
        return self.flipped if flip else self.normal


def _variants(surf: pygame.Surface) -> FrameVariants:
    flipped = pygame.transform.flip(surf, True, False)
    return FrameVariants(
        normal=surf,
        flipped=flipped,
        white=tinted(surf, FLASH_WHITE),
        white_flipped=tinted(flipped, FLASH_WHITE),
        red=red_tinted(surf),
        red_flipped=red_tinted(flipped),
    )


def _anim(
    grids: tuple[Grid, ...], palette: dict[str, RGBA], name: str, outline: bool = True
) -> tuple[FrameVariants, ...]:
    return tuple(
        _variants(grid_to_surface(g, palette, f"{name}[{i}]", outline)) for i, g in enumerate(grids)
    )


class SpriteBank:
    """Every Surface the renderer needs, built once (requires an initialised display)."""

    ROTATION_BUCKETS = 32

    def __init__(self) -> None:
        self.hero_idle = _anim((HERO_IDLE,), HERO_PALETTE, "hero_idle")[0]
        self.hero_walk = _anim(HERO_WALK, HERO_PALETTE, "hero_walk")
        self.hero_roll = _anim(HERO_ROLL, HERO_PALETTE, "hero_roll")
        self.wolf_run = _anim(WOLF_RUN, WOLF_PALETTE, "wolf_run")
        self.wolf_crouch = _anim((WOLF_CROUCH,), WOLF_PALETTE, "wolf_crouch")[0]
        self.wolf_bite = _anim((WOLF_BITE,), WOLF_PALETTE, "wolf_bite")[0]
        self.troll_walk = _anim(TROLL_WALK, TROLL_PALETTE, "troll_walk")
        self.troll_raised = _anim((TROLL_BOW_RAISED,), TROLL_PALETTE, "troll_raised")[0]
        self.troll_drawn = _anim((TROLL_BOW_DRAWN,), TROLL_PALETTE, "troll_drawn")[0]
        self.bullet = grid_to_surface(BULLET, BULLET_PALETTE, "bullet")
        self.torch = tuple(
            grid_to_surface(g, TORCH_PALETTE, f"torch[{i}]") for i, g in enumerate(TORCH)
        )
        self.crosshair = grid_to_surface(CROSSHAIR, CROSSHAIR_PALETTE, "crosshair")
        gun = grid_to_surface(GUN, GUN_PALETTE, "gun", outline=True)
        self._gun_right = _pivot_centered(gun, GUN_PIVOT)
        self._gun_left = pygame.transform.flip(self._gun_right, False, True)
        arrow = grid_to_surface(ARROW, ARROW_PALETTE, "arrow")
        self._arrow_rot = tuple(
            pygame.transform.rotate(arrow, -self._bucket_angle(i))
            for i in range(self.ROTATION_BUCKETS)
        )
        self._gun_rot: dict[tuple[int, bool], pygame.Surface] = {}

    def _bucket_angle(self, i: int) -> float:
        return 360.0 * i / self.ROTATION_BUCKETS

    def _bucket(self, angle_deg: float, buckets: int) -> int:
        return round(angle_deg / 360.0 * buckets) % buckets

    def arrow(self, angle_rad: float) -> pygame.Surface:
        """The arrow sprite rotated to the nearest of 32 cached angles."""
        return self._arrow_rot[self._bucket(math.degrees(angle_rad), self.ROTATION_BUCKETS)]

    def gun(self, angle_rad: float) -> pygame.Surface:
        """The gun rotated about its pivot (pivot at the centre of the returned Surface).

        Flipped vertically when aiming left so it is never upside down.
        """
        buckets = 64
        b = self._bucket(math.degrees(angle_rad), buckets)
        left = math.cos(angle_rad) < 0.0
        key = (b, left)
        if key not in self._gun_rot:
            base = self._gun_left if left else self._gun_right
            self._gun_rot[key] = pygame.transform.rotate(base, -360.0 * b / buckets)
        return self._gun_rot[key]


def _pivot_centered(surf: pygame.Surface, pivot: tuple[int, int]) -> pygame.Surface:
    """Pad ``surf`` so that ``pivot`` is the exact centre (so rotation keeps it fixed)."""
    px, py = pivot
    w, h = surf.get_size()
    half_w = max(px, w - px)
    half_h = max(py, h - py)
    out = pygame.Surface((half_w * 2, half_h * 2), pygame.SRCALPHA)
    out.blit(surf, (half_w - px, half_h - py))
    return out
