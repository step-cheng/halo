from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

SPORE_SHROOM_PALETTE: dict[str, RGBA] = {
    "p": (150, 80, 195, 255),  # main purple cap
    "d": (90, 40, 130, 255),  # dark purple (unused but available)
    "l": (200, 160, 235, 255),  # light highlight (unused)
    "w": (255, 255, 240, 255),  # white spots
    "s": (210, 190, 170, 255),  # stalk
    "b": (160, 150, 130, 255),  # stalk shadow (unused)
}

SPORE_CLOUD_PALETTE: dict[str, RGBA] = {
    "p": (160, 90, 210, 255),  # main purple
    "l": (200, 150, 235, 255),  # light centre
    "d": (110, 60, 160, 255),  # darker edge, hazy
}

_SPORE_SHROOM_IDLE: Grid = (
    "...........................",
    "...........................",
    ".........ppppppppp.........",
    ".......ppppppppppppp.......",
    "......ppppppppppppppp......",
    ".....ppppwpwppppwppppp.....",
    "....ppppppppppppppppppp....",
    "....ppppwpppppppppwppp.....",
    "....ppppppppppppppppppp....",
    "....ppppppppppppppppppp....",
    ".....ppppppppppppppppp.....",
    "......ppppppppppppppp......",
    ".......ppppppppppppp.......",
    ".........ssssssssss........",
    "..........ssssssss.........",
    "..........ssssssss.........",
    "..........ssssssss.........",
    "..........ssssssss.........",
    "..........ssssssss.........",
    "..........ssssssss.........",
    "...........................",
    "...........................",
)

SPORE_SHROOM_SWELL_FRAMES: tuple[Grid, ...] = (
    (
        "...........................",
        "...........................",
        ".........ppppppppp.........",
        ".......ppppppppppppp.......",
        "......ppppppppppppppp......",
        ".....ppppwpwppppwppppp.....",
        "....ppppppppppppppppppp....",
        "....ppppwpppppppppwppp.....",
        "....ppppppppppppppppppp....",
        "....ppppppppppppppppppp....",
        ".....ppppppppppppppppp.....",
        "......ppppppppppppppp......",
        ".......ppppppppppppp.......",
        ".........ssssssssss........",
        "..........ssssssss.........",
        "..........ssssssss.........",
        "..........ssssssss.........",
        "..........ssssssss.........",
        "..........ssssssss.........",
        "..........ssssssss.........",
        "...........................",
        "...........................",
    ),
    (
        "...........................",
        ".........ppppppppp.........",
        ".......ppppppppppppp.......",
        "......ppppppppppppppp......",
        ".....ppppppppppppppppp.....",
        "....pppppwpwppppwpppppp....",
        "...ppppppppppppppppppppp...",
        "...pppppwpppppppppwpppp....",
        "...ppppppppppppppppppppp...",
        "...ppppppppppppppppppppp...",
        "....ppppppppppppppppppp....",
        ".....ppppppppppppppppp.....",
        "......ppppppppppppppp......",
        ".......ppssssssssssp.......",
        "..........ssssssss.........",
        "..........ssssssss.........",
        "..........ssssssss.........",
        "..........ssssssss.........",
        "..........ssssssss.........",
        "..........ssssssss.........",
        "...........................",
        "...........................",
    ),
    (
        ".........ppppppppp.........",
        ".......ppppppppppppp.......",
        "......ppppppppppppppp......",
        ".....ppppppppppppppppp.....",
        "....ppppppppppppppppppp....",
        "...ppppppwpwppppwppppppp...",
        "..ppppppppppppppppppppppp..",
        "..ppppppwpppppppppwppppp...",
        "..ppppppppppppppppppppppp..",
        "..ppppppppppppppppppppppp..",
        "...ppppppppppppppppppppp...",
        "....ppppppppppppppppppp....",
        ".....ppppppppppppppppp.....",
        "......pppsssssssssspp......",
        "..........ssssssss.........",
        "..........ssssssss.........",
        "..........ssssssss.........",
        "..........ssssssss.........",
        "..........ssssssss.........",
        "..........ssssssss.........",
        "...........................",
        "...........................",
    ),
    (
        ".........ppppppppp.........",
        ".......ppppppppppppp.......",
        "......ppppppppppppppp......",
        ".....ppppppppppppppppp.....",
        "....ppppppppppppppppppp....",
        "...ppppppwpwppppwppppppp...",
        "..ppppppppppppppppppppppp..",
        "..ppppppwpppppppppwppppp...",
        "..ppppppppppppppppppppppp..",
        "..ppppppppppppppppppppppp..",
        "...ppppppppppppppppppppp...",
        "....ppppppppppppppppppp....",
        ".....ppppppppppppppppp.....",
        "......pppsssssssssspp......",
        "..........ssssssss.........",
        "..........ssssssss.........",
        "..........ssssssss.........",
        "..........ssssssss.........",
        "..........ssssssss.........",
        "..........ssssssss.........",
        "...........................",
        "...........................",
    ),
)

SPORE_CLOUD: Grid = (
    "......................",
    "......................",
    "...........ddddd......",
    "..........ddpppdd.....",
    ".........ddpppppdd....",
    "....ddddddpppppppd....",
    "...ddppppppppppppd....",
    "..ddpppppppppppppd....",
    "..dpppppppplpppppd....",
    "..dpppppplllllpppdd...",
    "..dpppppplllllppppdd..",
    "..ddpppplllllllppppdd.",
    "...ddpppplllllppppppd.",
    "....ddppplllllppppppd.",
    ".....dppppplppppppppd.",
    ".....dpppppppppppppdd.",
    ".....dppppppppppppdd..",
    ".....dpppppppdddddd...",
    ".....ddpppppdd........",
    "......ddpppdd.........",
    ".......ddddd..........",
    "......................",
)


class SporeShroomView(MonsterView):
    SPRITES = {
        "spore_shroom_idle": SpriteSpec((_SPORE_SHROOM_IDLE,), SPORE_SHROOM_PALETTE, outline=True),
        "spore_shroom_swell": SpriteSpec(SPORE_SHROOM_SWELL_FRAMES, SPORE_SHROOM_PALETTE, outline=True),
    }
    ANCHOR = (13, 21)
    POOF_COLOR = (160, 120, 220)


class SporeCloudView(ProjectileView):
    SPRITES = {
        "spore_cloud": SpriteSpec((SPORE_CLOUD,), SPORE_CLOUD_PALETTE, outline=False),
    }
    PUFF_COLOR = (180, 140, 220)
