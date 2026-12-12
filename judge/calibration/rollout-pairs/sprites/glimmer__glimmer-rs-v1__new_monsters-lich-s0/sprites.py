from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

LICH_PALETTE: dict[str, RGBA] = {
    "p": (110, 40, 160, 255),  # rotting purple robe
    "g": (210, 190, 80, 255),  # gold trim
    "b": (80, 180, 255, 255),  # glowing blue eyes / gem
    "s": (230, 230, 220, 255),  # bone
    "k": (30, 30, 30, 255),  # iron staff / crown
    "m": (90, 70, 130, 180),  # mist hem
}

SOUL_FLAME_PALETTE: dict[str, RGBA] = {
    "b": (80, 180, 255, 200),
    "l": (180, 220, 255, 120),
}

LICH_NORMAL: Grid = (
    "....................................",
    "....................................",
    "..............k..........k..........",
    "............kkk.........kkk.........",
    "....................................",
    "....................................",
    "..............s..........s..........",
    "..............sss........sss........",
    "............sbsbs.......sbsbs.......",
    "....................................",
    ".......ggpppgpppgpppgpppgpppg.......",
    ".......ggpppgpppgpppgpppgpppg.......",
    ".......ggpppgpppgpppgpppgpppg.......",
    ".......ggpppgpppgpppgpppgpppg.......",
    ".......ggpppgpppgpppgpppgpppg.......",
    ".......ggpppgpppgpppgpppgpppg.......",
    ".......ggpppgpppgpppgpppgpppg.......",
    ".......ggpppgpppgpppgpppgpppg.......",
    "....k....gppppppppppppppppg.........",
    ".........gppppppppppppppppg.........",
    "....k....gppppppppppppppppg.........",
    ".........gppppppppppppppppg.........",
    "....k....gppppppppppppppppg.........",
    ".........gppppppppppppppppg.........",
    "....k....gppppppppppppppppg.........",
    ".........gppppppppppppppppg.........",
    "....k....gppppppppppppppppg.........",
    ".........gppppppppppppppppg.........",
    "....k....gppppppppppppppppg.........",
    ".........gppppppppppppppppg.........",
    "....k....gppppppppppppppppg.........",
    ".........gppppppppppppppppg.........",
    "....k....gppppppppppppppppg.........",
    ".........gppppppppppppppppg.........",
    "............mmmmmmmmmmmm............",
    "............mmmmmmmmmmmm............",
    "............mmmmmmmmmmmm............",
    "............mmmmmmmmmmmm............",
    "............mmmmmmmmmmmm............",
    "............mmmmmmmmmmmm............",
    "............mmmmmmmmmmmm............",
    "............mmmmmmmmmmmm............",
    "....................................",
    "....................................",
    "....................................",
    "....................................",
    "....................................",
    "....................................",
    "....................................",
    "....................................",
    "....................................",
    "....................................",
    "....................................",
    "....................................",
    "....................................",
    "....................................",
)

LICH_RAISED: Grid = (
    "....................................",
    "....................................",
    "..............k..........k..........",
    "............kkk.........kkk.........",
    "....k...............................",
    "....k...............................",
    "....k...............................",
    "....k...............................",
    "....k...............................",
    "....k...............................",
    ".......ggpppgpppgpppgpppgpppg.......",
    ".......ggpppgpppgpppgpppgpppg.......",
    ".......ggpppgpppgpppgpppgpppg.......",
    ".......ggpppgpppgpppgpppgpppg.......",
    ".......ggpppgpppgpppgpppgpppg.......",
    ".......ggpppgpppgpppgpppgpppg.......",
    ".......ggpppgpppgpppgpppgpppg.......",
    ".......ggpppgpppgpppgpppgpppg.......",
    ".........gppppppppppppppppg.........",
    ".........gppppppppppppppppg.........",
    ".........gppppppppppppppppg.........",
    ".........gppppppppppppppppg.........",
    ".........gppppppppppppppppg.........",
    ".........gppppppppppppppppg.........",
    ".........gppppppppppppppppg.........",
    ".........gppppppppppppppppg.........",
    ".........gppppppppppppppppg.........",
    ".........gppppppppppppppppg.........",
    ".........gppppppppppppppppg.........",
    ".........gppppppppppppppppg.........",
    ".........gppppppppppppppppg.........",
    ".........gppppppppppppppppg.........",
    ".........gppppppppppppppppg.........",
    ".........gppppppppppppppppg.........",
    "............mmmmmmmmmmmm............",
    "............mmmmmmmmmmmm............",
    "............mmmmmmmmmmmm............",
    "............mmmmmmmmmmmm............",
    "............mmmmmmmmmmmm............",
    "............mmmmmmmmmmmm............",
    "............mmmmmmmmmmmm............",
    "............mmmmmmmmmmmm............",
    "....................................",
    "....................................",
    "....................................",
    "....................................",
    "....................................",
    "....................................",
    "....................................",
    "....................................",
    "....................................",
    "....................................",
    "....................................",
    "....................................",
    "....................................",
    "....................................",
)

SOUL_FLAME_GRID: Grid = (
    "....l....",
    "...lbl...",
    "..blblb..",
    ".blbblbl.",
    "..blblb..",
    "...lbl...",
    "....l....",
)


class LichView(MonsterView):
    SPRITES = {
        "lich_normal": SpriteSpec((LICH_NORMAL,), LICH_PALETTE, outline=True),
        "lich_raised": SpriteSpec((LICH_RAISED,), LICH_PALETTE, outline=True),
    }
    ANCHOR = (18, 48)
    POOF_COLOR = (130, 90, 180)


class SoulFlameView(ProjectileView):
    SPRITES = {
        "soul_flame": SpriteSpec((SOUL_FLAME_GRID,), SOUL_FLAME_PALETTE, outline=False),
    }
    PUFF_COLOR = (120, 180, 255)
