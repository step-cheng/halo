from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

DAIRY_COW_PALETTE: dict[str, RGBA] = {
    "w": (245, 245, 240, 255),  # white
    "b": (32, 32, 36, 255),  # black
    "p": (255, 160, 180, 255),  # pink udder / nose
    "e": (20, 20, 20, 255),  # eye
}

DAIRY_COW_WALK: tuple[Grid, ...] = (
    (
        "................................................",
        "................................................",
        "................................................",
        "................................................",
        "................................................",
        "..................................wbbwwwwwwwwww.",
        "..................................wbbwwwwwwwwww.",
        "..................................wwwwwwwwwwwww.",
        "..................................wwwwwwwweewww.",
        "....wwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwweewpp.",
        "....wwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwppp.",
        "....bwwwwwwwwwwwwwwwbbbbbbbwwwwwwbbbwwwwwwwwppp.",
        "....bwwwbbbbbbwwwwwwbbbbbbbwwwwwwbbbwwwwwwwwwpp.",
        "....wwwwbbbbbbwwwwwwbbbbbbbwwwwwwbbbwwwwwwwwwww.",
        "....wwwwbbbbbbwwwwwwbbbbbbbwwwwwwwwwwwwwwwwwwww.",
        "....wwwwbbbbbbwwwwwwbbbbbbbwwwwwwwwww...........",
        "....wwwwbbbbbbwwwwwwwwwwwwwwwwwwwwwww...........",
        "....wwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwww...........",
        "....wwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwww...........",
        "....wwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwww...........",
        "....wwwwwwwwwpppppppppppwwwwwwwwwwwww...........",
        ".......wwww..ppppppppppp..wwww...wwww...........",
        ".......wwww..ppppppppppp..wwww...wwww...........",
        ".......wwww..ppppppppppp..wwww...wwww...........",
        ".......wwww....wwww.......wwww...wwww...........",
        ".......wwww....wwww.......wwww...wwww...........",
        ".......wwww....wwww.......wwww...wwww...........",
        ".......wwww....wwww.......wwww...wwww...........",
        "................................................",
        "................................................",
    ),
    (
        "................................................",
        "................................................",
        "................................................",
        "................................................",
        "................................................",
        "..................................wbbwwwwwwwwww.",
        "..................................wbbwwwwwwwwww.",
        "..................................wwwwwwwwwwwww.",
        "..................................wwwwwwwweewww.",
        "....wwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwweewpp.",
        "....wwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwppp.",
        "....bwwwwwwwwwwwwwwwbbbbbbbwwwwwwbbbwwwwwwwwppp.",
        "....bwwwbbbbbbwwwwwwbbbbbbbwwwwwwbbbwwwwwwwwwpp.",
        "....wwwwbbbbbbwwwwwwbbbbbbbwwwwwwbbbwwwwwwwwwww.",
        "....wwwwbbbbbbwwwwwwbbbbbbbwwwwwwwwwwwwwwwwwwww.",
        "....wwwwbbbbbbwwwwwwbbbbbbbwwwwwwwwww...........",
        "....wwwwbbbbbbwwwwwwwwwwwwwwwwwwwwwww...........",
        "....wwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwww...........",
        "....wwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwww...........",
        "....wwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwww...........",
        "....wwwwwwwwwpppppppppppwwwwwwwwwwwwww..........",
        "......wwww...ppppppppppp...wwww...wwww..........",
        "......wwww...ppppppppppp...wwww...wwww..........",
        "......wwww...ppppppppppp...wwww...wwww..........",
        "......wwww......wwww.......wwww...wwww..........",
        "......wwww......wwww.......wwww...wwww..........",
        "......wwww......wwww.......wwww...wwww..........",
        "......wwww......wwww.......wwww...wwww..........",
        "................................................",
        "................................................",
    ),
)


class DairyCowView(MonsterView):
    SPRITES = {
        "dairy_cow_walk": SpriteSpec(DAIRY_COW_WALK, DAIRY_COW_PALETTE, outline=True),
    }
    ANCHOR = (24, 28)
    POOF_COLOR = (250, 210, 220)
