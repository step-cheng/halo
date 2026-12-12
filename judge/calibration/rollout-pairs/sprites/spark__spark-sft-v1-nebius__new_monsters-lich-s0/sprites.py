from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

LICH_PALETTE: dict[str, RGBA] = {
    "p": (108, 58, 130, 255),  # rotting purple robes
    "d": (68, 36, 84, 255),  # dark purple shading
    "l": (158, 118, 182, 255),  # light purple highlight
    "g": (212, 176, 64, 255),  # gold trim
    "i": (72, 72, 82, 255),  # iron crown / staff metal
    "k": (36, 36, 44, 255),  # black iron staff
    "e": (90, 170, 255, 255),  # blue gem
    "b": (120, 220, 255, 255),  # glowing blue eye sockets
    "w": (232, 228, 220, 255),  # bone skull
    "s": (200, 200, 210, 255),  # bone shading
    "m": (175, 195, 215, 255),  # mist
    "o": (98, 78, 110, 255),  # darker robe edge
}

SOUL_FLAME_PALETTE: dict[str, RGBA] = {
    "b": (90, 160, 255, 255),  # outer blue
    "c": (140, 200, 255, 255),  # mid blue
    "w": (220, 240, 255, 255),  # inner white core
    "g": (60, 100, 200, 255),  # deeper glow
}

LICH_IDLE_FRAMES: tuple[Grid, ...] = (
    (
        "................................",
        "..............iii.iii...........",
        ".............iiiiiiiii..........",
        ".............i.......i..........",
        "............i..wwwww..i.........",
        "............i.wwwwwbw.i.........",
        ".............iwwb..bwwi.........",
        ".............iwwb..bww..........",
        "..............wwssssw...........",
        "..............wwswwsw...........",
        "...........ggggggggggggg........",
        "..........gpppppppppppppg.......",
        ".........gppplppppppplppg.......",
        ".........gppdppppppppdppg.k.....",
        ".........gppdppppppppdppg.k.....",
        ".........gppdppppppppdppg.k.....",
        "........gpppdppppppppdpppgk.....",
        "........gpppdppppppppdpppgk.....",
        "........gpppdppppppppdpppgke....",
        "........gpppppppppppppppgkek....",
        "........gpppppppppppppppgk.k....",
        "........gpppppppppppppppgk......",
        "........gpppppppppppppppgk......",
        "........gppppdppppppdpppgk......",
        "........gppppdppppppdpppgk......",
        ".......gpppppdpppppdpppppgk.....",
        ".......gpppppdpppppdpppppgk.....",
        ".......gpppppppppppppppppg......",
        ".......gpppppppppppppppppg......",
        ".......gpppppppppppppppppg......",
        "......gpppppppppppppppppppg.....",
        "......gpppdpppppppppdpppg.......",
        "......g.ppd.m...m....dpp.g......",
        ".......g..m..m.m.m...g..........",
        "........g..m.m.m.m..g...........",
        ".........g.m.m.m.m.g............",
        "..........g...m...g.............",
        "...........ggggggg..............",
    ),
    (
        "................................",
        "..............iii.iii...........",
        ".............iiiiiiiii..........",
        ".............i.......i..........",
        "............i..wwwww..i.........",
        "............i.wwwwwbw.i.........",
        ".............iwwb..bwwi.........",
        ".............iwwb..bww..........",
        "..............wwssssw...........",
        "..............wwswwsw...........",
        "...........ggggggggggggg........",
        "..........gpppppppppppppg.......",
        ".........gppplppppppplppg.......",
        ".........gppdppppppppdppg.k.....",
        ".........gppdppppppppdppg.k.....",
        ".........gppdppppppppdppg.k.....",
        "........gpppdppppppppdpppgk.....",
        "........gpppdppppppppdpppgk.....",
        "........gpppdppppppppdpppgke....",
        "........gpppppppppppppppgkek....",
        "........gpppppppppppppppgk.k....",
        "........gpppppppppppppppgk......",
        "........gpppppppppppppppgk......",
        "........gppppdppppppdpppgk......",
        "........gppppdppppppdpppgk......",
        ".......gpppppdpppppdpppppgk.....",
        ".......gpppppdpppppdpppppgk.....",
        ".......gpppppppppppppppppg......",
        ".......gpppppppppppppppppg......",
        ".......gpppppppppppppppppg......",
        "......gpppppppppppppppppppg.....",
        "......gpppdpppppppppdpppg.......",
        ".......g..m..m.m.m...g..........",
        "........g..m.m.m.m..g...........",
        ".........g.m.m.m.m.g............",
        "..........g...m...g.............",
        "...........ggggggg..............",
        "................................",
    ),
)

_LICH_RAISED: Grid = (
    "................................",
    "..............iii.iii...k.......",
    ".............iiiiiiiii.kek......",
    ".............i.......i.k.k......",
    "............i..wwwww..ik........",
    "............i.wwwwwbw.ik........",
    ".............iwwb..bwwik........",
    ".............iwwb..bww.k........",
    "..............wwssssw..k........",
    "..............wwswwsw.k.........",
    "...........gggggggggggggk.......",
    "..........gpppppppppppppgk......",
    ".........gppplppppppplppgk......",
    ".........gppdppppppppdppg.......",
    ".........gppdppppppppdppg.......",
    ".........gppdppppppppdppg.......",
    "........gpppdppppppppdpppg......",
    "........gpppdppppppppdpppg......",
    "........gpppdppppppppdpppg......",
    "........gpppppppppppppppg.......",
    "........gpppppppppppppppg.......",
    "........gpppppppppppppppg.......",
    "........gpppppppppppppppg.......",
    "........gppppdppppppdpppg.......",
    "........gppppdppppppdpppg.......",
    ".......gpppppdpppppdpppppg......",
    ".......gpppppdpppppdpppppg......",
    ".......gpppppppppppppppppg......",
    ".......gpppppppppppppppppg......",
    ".......gpppppppppppppppppg......",
    "......gpppppppppppppppppppg.....",
    "......gpppdpppppppppdpppg.......",
    "......g.ppd.m...m....dpp.g......",
    ".......g..m..m.m.m...g..........",
    "........g..m.m.m.m..g...........",
    ".........g.m.m.m.m.g............",
    "..........g...m...g.............",
    "...........ggggggg..............",
)

SOUL_FLAME: Grid = (
    "..b..",
    ".bcb.",
    "bcwcb",
    ".cwc.",
    "..b..",
)


class LichView(MonsterView):
    SPRITES = {
        "lich_idle": SpriteSpec(LICH_IDLE_FRAMES, LICH_PALETTE, outline=True),
        "lich_raise": SpriteSpec((_LICH_RAISED,), LICH_PALETTE, outline=True),
    }
    ANCHOR = (16, 36)
    POOF_COLOR = (140, 140, 255)


class SoulFlameView(ProjectileView):
    SPRITES = {
        "soul_flame": SpriteSpec((SOUL_FLAME,), SOUL_FLAME_PALETTE, outline=False),
    }
    PUFF_COLOR = (90, 160, 255)
