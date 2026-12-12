from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

PUPPET_MASTER_PALETTE: dict[str, RGBA] = {
    "k": (34, 32, 44, 255),  # dark cloak outer
    "c": (58, 54, 72, 255),  # cloak mid
    "d": (22, 20, 30, 255),  # cloak shadow / hood interior
    "b": (139, 90, 43, 255),  # wood bar dark
    "l": (180, 130, 66, 255),  # wood highlight
    "s": (210, 210, 200, 255),  # strings
    "h": (232, 190, 150, 255),  # hands / face skin
    "f": (110, 90, 70, 255),  # face shadow under hood
    "e": (240, 235, 220, 255),  # eye glint
    "r": (140, 40, 40, 255),  # cloak clasp
}

PUPPET_DOLL_PALETTE: dict[str, RGBA] = {
    "w": (185, 140, 90, 255),  # wood body
    "l": (220, 185, 130, 255),  # wood highlight
    "d": (120, 80, 50, 255),  # wood shadow
    "r": (180, 60, 60, 255),  # red shirt
    "b": (60, 80, 140, 255),  # blue pants
    "h": (232, 200, 160, 255),  # skin / head
    "k": (50, 40, 30, 255),  # outline-ish via palette but outline disabled
    "y": (240, 220, 120, 255),  # button / eye
    "s": (200, 200, 190, 255),  # string on top
}

PUPPET_MASTER_WALK: tuple[Grid, ...] = (
    (
        "................................",
        "............kkkkkkk.............",
        "..........kkkccccckkk...........",
        ".........kkccccccccckk..........",
        "........kcccccccc.ccck..........",
        "........kcccccdddccccc.k........",
        ".......kcccc.dffffdcccck........",
        ".......kcccc.dffffdcccck........",
        ".......kcccc.ddhh.dcccck........",
        ".......kccccc.ddd.ccccck........",
        "........kccccccccccccckk........",
        ".......kccccccccccccccccck......",
        "......kccccccccccccccccccck.....",
        "......kcccchkkkk.kkhkccckck.....",
        "......kccchhh..k..hhhccckck.....",
        ".....kkcbblhllllbblhllllbck.....",
        ".....kckbbl.llllbbl.llllbck.....",
        ".....kccsk.....s.....ksccck.....",
        ".....kccsck...ksk...kcsccck.....",
        ".....kccscc.kkkskkk.ccscck......",
        ".....kccsccccccsccccccscck......",
        ".....kccccccccr.rcccccccck......",
        ".....kccccccccccccccccccck......",
        "......kccccc.......ccccc.k......",
        "......kccccc.......ccccc.k......",
        "......kccc.c.......c.cccck......",
        "......kccc.c.......c.cccck......",
        ".......kkk.........kkk.k........",
        "................................",
        "................................",
    ),
    (
        "................................",
        "............kkkkkkk.............",
        "..........kkkccccckkk...........",
        ".........kkccccccccckk..........",
        "........kcccccccc.ccck..........",
        "........kcccccdddccccc.k........",
        ".......kcccc.dffffdcccck........",
        ".......kcccc.dffffdcccck........",
        ".......kcccc.ddhh.dcccck........",
        ".......kccccc.ddd.ccccck........",
        "........kccccccccccccckk........",
        ".......kccccccccccccccccck......",
        "......kccccccccccccccccccck.....",
        "......kcccchkkkk.kkhkccckck.....",
        "......kccchhh..k..hhhccckck.....",
        ".....kkcbblhllllbblhllllbck.....",
        ".....kckbbl.llllbbl.llllbck.....",
        ".....kccsk.....s.....ksccck.....",
        ".....kccsck...ksk...kcsccck.....",
        ".....kccscc.kkkskkk.ccscck......",
        ".....kccsccccccsccccccscck......",
        ".....kccccccccr.rcccccccck......",
        ".....kccccccccccccccccccck......",
        "......kccccc.......ccccc.k......",
        "......kccc.c.......c.cccck......",
        "......kccc.c.......c.cccck......",
        "......kccc.c.......c.cccck......",
        ".......kkk.........kkk.k........",
        "................................",
        "................................",
    ),
)

PUPPET_MASTER_RAISED: Grid = (
    "................................",
    "............kkkkkkk.............",
    "..........kkkccccckkk...........",
    ".........kkccccccccckk..........",
    "........kcccccccc.ccck..........",
    "........kcccccdddccccc.k........",
    ".......kcccc.dffffdcccck........",
    ".......kcccc.dffffdcccck........",
    ".......kcccc.ddhh.dcccck........",
    ".......kccccc.ddd.ccccck........",
    "........kccccccccccccckk........",
    ".......kccccccccccccccccck......",
    "......kccccccccccccccccccck.....",
    "......kcbblhllllbblhllllbck.....",
    "......kcbblhllllbblhllllbck.....",
    ".....kkcskhhh..s..hhhksckck.....",
    ".....kcksk.h...s...h.kskcck.....",
    ".....kccsk.....s.....ksccck.....",
    ".....kccsck...ksk...kcsccck.....",
    ".....kccscc.kkkskkk.ccscck......",
    ".....kccsccccccsccccccscck......",
    ".....kccccccccr.rcccccccck......",
    ".....kccccccccccccccccccck......",
    "......kccccc.......ccccc.k......",
    "......kccccc.......ccccc.k......",
    "......kccc.c.......c.cccck......",
    "......kccc.c.......c.cccck......",
    ".......kkk.........kkk.k........",
    "................................",
    "................................",
)

PUPPET_DOLL: Grid = (
    ".....s.....",
    "....sss....",
    "..h.hhh.h..",
    "..hhhhhhh..",
    "...hhhhh...",
    "...wwwww...",
    "...wrrrw...",
    "...wrrrw...",
    "...wrrrw...",
    "...wbbbw...",
    "...wbbbw...",
    "....www....",
    "....d.d....",
)


class PuppetMasterView(MonsterView):
    SPRITES = {
        "puppet_master_walk": SpriteSpec(PUPPET_MASTER_WALK, PUPPET_MASTER_PALETTE, outline=True),
        "puppet_master_raise": SpriteSpec((PUPPET_MASTER_RAISED,), PUPPET_MASTER_PALETTE, outline=True),
    }
    ANCHOR = (16, 30)
    POOF_COLOR = (60, 55, 70)


class PuppetDollView(ProjectileView):
    SPRITES = {
        "puppet_doll": SpriteSpec((PUPPET_DOLL,), PUPPET_DOLL_PALETTE, outline=True),
    }
    PUFF_COLOR = (180, 140, 110)
