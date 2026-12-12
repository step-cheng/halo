from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

LICH_PALETTE: dict[str, RGBA] = {
    "p": (96, 56, 132, 255),  # purple robe
    "d": (64, 36, 96, 255),  # dark purple
    "l": (138, 102, 184, 255),  # light purple highlight
    "g": (212, 175, 72, 255),  # gold trim
    "k": (58, 58, 66, 255),  # iron crown / staff dark
    "j": (88, 88, 96, 255),  # iron highlight
    "h": (232, 228, 216, 255),  # bone
    "s": (198, 190, 176, 255),  # bone shade
    "b": (90, 160, 255, 255),  # glowing blue
    "e": (60, 110, 210, 255),  # deeper blue
    "i": (40, 40, 48, 255),  # staff shaft black iron
    "m": (176, 196, 210, 255),  # mist light
    "t": (140, 164, 180, 255),  # mist dark
}

SOUL_FLAME_PALETTE: dict[str, RGBA] = {
    "b": (108, 170, 255, 255),  # outer blue
    "c": (72, 120, 220, 255),  # deeper blue
    "w": (210, 235, 255, 255),  # inner white-blue core
    "l": (160, 210, 255, 255),  # light highlight
}

LICH_FLOAT: tuple[Grid, ...] = (
    (
        "....................................",
        "....................................",
        "..............kk...kk...............",
        ".............kkkk.kkkk..............",
        "............kjkkkkkkjkk.............",
        "...........kjjhhhhhhjjk.............",
        "...........khhshhhshhhk.............",
        "...........khhbbhhbbhhk.............",
        "...........khhshhhshhhk.............",
        "...........khhshssshhhk.............",
        "............khhhhhhhhk..............",
        ".............khhhhhhk...............",
        ".............pggggggp...............",
        "............pgllllllgp..............",
        "...........pglllppplllgp............",
        "..........pgllpdpppdpllgp...........",
        "..........pgllpppppppllgp.....ib....",
        "..........pgllpppppppllgp.....ib....",
        "..........pgllpppppppllgp....bib....",
        "..........pgllpdpdplpllgp....bib....",
        "..........pgllpppppppllgp....bib....",
        "..........pgllpdpdplpllgp....bib....",
        "..........pgldpppppppldgp....bib....",
        "..........pgllpppppppllgp....bib....",
        "..........pgllpdpdplpllgp....bib....",
        "..........pgllpppppppllgp....bib....",
        "...........pgllpppppllgp.....bib....",
        "...........pgldpppppldgp.....ib.....",
        "............pgppppppgp......ib......",
        "............pgppppppgp......ib......",
        ".............pgppppgp.......ib......",
        ".............tmmppmmmt..............",
        "..............tmmmmmmt..............",
        "...............tmmmt................",
        "................ttt.................",
        "....................................",
    ),
    (
        "....................................",
        "....................................",
        "..............kk...kk...............",
        ".............kkkk.kkkk..............",
        "............kjkkkkkkjkk.............",
        "...........kjjhhhhhhjjk.............",
        "...........khhshhhshhhk.............",
        "...........khhbbhhbbhhk.............",
        "...........khhshhhshhhk.............",
        "...........khhshssshhhk.............",
        "............khhhhhhhhk..............",
        ".............khhhhhhk...............",
        ".............pggggggp...............",
        "............pgllllllgp..............",
        "...........pglllppplllgp............",
        "..........pgllpdpppdpllgp...........",
        "..........pgllpppppppllgp.....ib....",
        "..........pgllpppppppllgp.....ib....",
        "..........pgllpppppppllgp....bib....",
        "..........pgllpdpdplpllgp....bib....",
        "..........pgllpppppppllgp....bib....",
        "..........pgllpdpdplpllgp....bib....",
        "..........pgldpppppppldgp....bib....",
        "..........pgllpppppppllgp....bib....",
        "..........pgllpdpdplpllgp....bib....",
        "..........pgllpppppppllgp....bib....",
        "...........pgllpppppllgp.....bib....",
        "...........pgldpppppldgp.....ib.....",
        "............pgppppppgp......ib......",
        "............pgppppppgp.......ib.....",
        ".............pgppppgp.......ib......",
        "..............mmppmmm...............",
        ".............tmmmmmmt...............",
        "..............tmmmt.................",
        "...............ttt..................",
        "....................................",
    ),
)

LICH_RAISED: Grid = (
    "....................................",
    "...........................ib.......",
    "..............kk...kk.....bib.......",
    ".............kkkk.kkkk....bib.......",
    "............kjkkkkkkjkk..bib........",
    "...........kjjhhhhhhjjk..bib........",
    "...........khhshhhshhhk..bib........",
    "...........khhbbhhbbhhk..bib........",
    "...........khhshhhshhhk..bib........",
    "...........khhshssshhhk..bib........",
    "............khhhhhhhhkggggg.........",
    ".............khhhhhhkgllllg.........",
    ".............pggggggpgllllg.........",
    "............pgllllllgpdlllg.........",
    "...........pglllppplllgpllg.........",
    "..........pgllpdpppdpllgpllg........",
    "..........pgllpppppppllgpllg........",
    "..........pgllpppppppllgpllg........",
    "..........pgllpppppppllgpllg........",
    "..........pgllpdpdplpllgpllg........",
    "..........pgllpppppppllgpllg........",
    "..........pgllpdpdplpllgpllg........",
    "..........pgldpppppppldgpllg........",
    "..........pgllpppppppllgpllg........",
    "..........pgllpdpdplpllgpllg........",
    "..........pgllpppppppllgpllg........",
    "...........pgllpppppllgplg..........",
    "...........pgldpppppldgpg...........",
    "............pgppppppgp.g............",
    "............pgppppppgp..............",
    ".............pgppppgp...............",
    ".............tmmppmmmt..............",
    "..............tmmmmmmt..............",
    "...............tmmmt................",
    "................ttt.................",
    "....................................",
)

SOUL_FLAME: Grid = (
    "....b....",
    "...bbb...",
    "..bbwb...",
    "..bwwlb..",
    ".bbwwllb.",
    ".bwwwwwb.",
    ".bwwwwwb.",
    "..bwwwb..",
    "...bbb...",
)


class LichView(MonsterView):
    SPRITES = {
        "lich_float": SpriteSpec(LICH_FLOAT, LICH_PALETTE, outline=True),
        "lich_raise": SpriteSpec((LICH_RAISED,), LICH_PALETTE, outline=True),
    }
    ANCHOR = (18, 33)
    POOF_COLOR = (120, 100, 160)


class SoulFlameView(ProjectileView):
    SPRITES = {
        "soul_flame": SpriteSpec((SOUL_FLAME,), SOUL_FLAME_PALETTE, outline=False),
    }
    PUFF_COLOR = (120, 170, 255)
