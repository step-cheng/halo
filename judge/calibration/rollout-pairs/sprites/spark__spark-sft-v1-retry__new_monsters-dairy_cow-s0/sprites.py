from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

DAIRY_COW_PALETTE: dict[str, RGBA] = {
    "w": (245, 245, 245, 255),  # white
    "k": (28, 28, 28, 255),  # black
    "p": (255, 160, 180, 255),  # pink udder / nose
    "h": (232, 208, 160, 255),  # horn
}

DAIRY_COW_WALK: tuple[Grid, ...] = (
    (
        ".........................................................",
        ".........................................................",
        ".........................................................",
        ".........................................................",
        ".........................................................",
        "...........................................h.h...........",
        "........................................wwhwwwhwwww......",
        "........................................wwwwwwwwwww......",
        "........wwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwww......",
        "......wwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwkkkwwwww......",
        "......wwwwwwkkkkkkkkwwwwwwwwwwwwkkkkkwwwwwwkkkwwwww......",
        "......wwwwwwkkkkkkkkwwwkkkkkkwwwkkkkkwwwwwwkkkwwwww......",
        "......wwwwwwkkkkkkkkwwwkkkkkkwwwkkkkkwwwwwwwwwwwppp......",
        "......wwwwwwkkkkkkkkwwwkkkkkkwwwkkkkkwwwwwwwwwwwppp......",
        "......wwwwwwkkkkkkkkwwwkkkkkkwwwwwwwwwwwwwwwwwwwppp......",
        "........wwwwwwwwwwwwwwwkkkkkkwwwwwwwwwwwwwwwwwwwppp......",
        "........wwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwww......",
        "........wwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwww................",
        "........wwwwwwwwwwwwwwppppppppppwwwwwwwww................",
        "...........wwww....wwwppppppppppww....wwww...............",
        "...........wwww....wwwppppppppppww....wwww...............",
        "...........wwww....wwwppppppppppww....wwww...............",
        "...........wwww....wwwppppppppppww....wwww...............",
        "...........wwww....wwww.......wwww....wwww...............",
        "...........wwww....wwww.......wwww....wwww...............",
        "...........wwww....wwww.......wwww....wwww...............",
        "...........kkkk....kkkk.......kkkk....kkkk...............",
        ".........................................................",
        ".........................................................",
        ".........................................................",
    ),
    (
        ".........................................................",
        ".........................................................",
        ".........................................................",
        ".........................................................",
        ".........................................................",
        "...........................................h.h...........",
        "........................................wwhwwwhwwww......",
        "........................................wwwwwwwwwww......",
        "........wwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwww......",
        "......wwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwkkkwwwww......",
        "......wwwwwwkkkkkkkkwwwwwwwwwwwwkkkkkwwwwwwkkkwwwww......",
        "......wwwwwwkkkkkkkkwwwkkkkkkwwwkkkkkwwwwwwkkkwwwww......",
        "......wwwwwwkkkkkkkkwwwkkkkkkwwwkkkkkwwwwwwwwwwwppp......",
        "......wwwwwwkkkkkkkkwwwkkkkkkwwwkkkkkwwwwwwwwwwwppp......",
        "......wwwwwwkkkkkkkkwwwkkkkkkwwwwwwwwwwwwwwwwwwwppp......",
        "........wwwwwwwwwwwwwwwkkkkkkwwwwwwwwwwwwwwwwwwwppp......",
        "........wwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwww......",
        "........wwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwww................",
        "........wwwwwwwwwwwwwwppppppppppwwwwwwwww................",
        "..........wwww....wwwppppppppppww....wwww................",
        "..........wwww....wwwppppppppppww....wwww................",
        "..........wwww....wwwppppppppppww....wwww................",
        "..........wwww....wwwppppppppppww....wwww................",
        "..........wwww....wwww.......wwww....wwww................",
        "..........wwww....wwww.......wwww....wwww................",
        "..........wwww....wwww.......wwww....wwww................",
        "..........kkkk....kkkk.......kkkk....kkkk................",
        ".........................................................",
        ".........................................................",
        ".........................................................",
    ),
)


class DairyCowView(MonsterView):
    SPRITES = {
        "dairy_cow_walk": SpriteSpec(DAIRY_COW_WALK, DAIRY_COW_PALETTE, outline=True),
    }
    ANCHOR = (27, 27)
    POOF_COLOR = (245, 235, 230)
