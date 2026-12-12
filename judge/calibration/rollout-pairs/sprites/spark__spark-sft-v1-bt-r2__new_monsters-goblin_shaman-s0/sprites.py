from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

GOBLIN_SHAMAN_PALETTE: dict[str, RGBA] = {
    "g": (92, 160, 74, 255),
    "d": (64, 118, 52, 255),
    "l": (132, 194, 112, 255),
    "s": (235, 226, 200, 255),
    "k": (165, 145, 115, 255),
    "h": (140, 120, 90, 255),
    "c": (122, 92, 62, 255),
    "p": (142, 112, 72, 255),
    "u": (98, 76, 52, 255),
    "e": (210, 60, 60, 255),
    "n": (50, 90, 200, 255),
    "b": (200, 60, 60, 255),
    "t": (132, 102, 62, 255),
    "w": (255, 250, 220, 255),
    "a": (30, 30, 30, 255),
    "y": (255, 240, 100, 255),
    "o": (255, 160, 40, 255),
    "r": (220, 80, 20, 255),
}

GOBLIN_FIREBALL_PALETTE: dict[str, RGBA] = {
    "y": (255, 240, 100, 255),
    "o": (255, 160, 40, 255),
    "r": (220, 80, 20, 255),
    "w": (255, 255, 240, 255),
}

GOBLIN_SHAMAN_WALK: tuple[Grid, ...] = (
    (
        "......................",
        "......................",
        "...............y......",
        "..............oto.....",
        "...............t......",
        ".....kk........tkk....",
        ".......sssssssst......",
        ".......swasswawt......",
        ".......sssssssst......",
        "......................",
        "......cpppenpppc......",
        "......cpuuuguppc......",
        "......cpuugggppc......",
        "......ccpugugpcc......",
        "......ccggggggcc......",
        "........gg..gg........",
        "........gg..gg........",
        ".......ddd..ddd.......",
        "......................",
    ),
    (
        "......................",
        "......................",
        "...............y......",
        "..............oto.....",
        "...............t......",
        ".....kk........tkk....",
        ".......sssssssst......",
        ".......swasswawt......",
        ".......sssssssst......",
        "......................",
        "......cpppenpppc......",
        "......cpuuuguppc......",
        "......cpuugggppc......",
        "......ccpugugpcc......",
        "......ccggggggcc......",
        ".........gg.gg........",
        ".........gg.gg........",
        "........ddd.ddd.......",
        "......................",
    ),
)

GOBLIN_SHAMAN_CAST: Grid = (
    "..............y.......",
    ".............oto......",
    ".............oto......",
    "..............t.......",
    "..............t.......",
    ".....kk.......t.kk....",
    ".......sssssssts......",
    ".......swasswaws......",
    ".......sssssssss......",
    "......................",
    "......cpppenpppc......",
    "......cpuuuguppc......",
    "......cpuugggppc......",
    "......ccpugugpcc......",
    "......ccggggggcc......",
    "........gg..gg........",
    "........gg..gg........",
    ".......ddd..ddd.......",
    "......................",
)

GOBLIN_FIREBALL: Grid = (
    "..yyy..",
    ".yoooy.",
    "yoooooy",
    "yooowoy",
    "yoooooy",
    ".yoooy.",
    "..yyy..",
)


class GoblinShamanView(MonsterView):
    SPRITES = {
        "goblin_shaman_walk": SpriteSpec(GOBLIN_SHAMAN_WALK, GOBLIN_SHAMAN_PALETTE, outline=True),
        "goblin_shaman_cast": SpriteSpec((GOBLIN_SHAMAN_CAST,), GOBLIN_SHAMAN_PALETTE, outline=True),
    }
    ANCHOR = (11, 19)
    POOF_COLOR = (110, 150, 90)


class GoblinFireballView(ProjectileView):
    SPRITES = {
        "goblin_fireball": SpriteSpec((GOBLIN_FIREBALL,), GOBLIN_FIREBALL_PALETTE, outline=False),
    }
    PUFF_COLOR = (255, 180, 80)
