from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

BALLOON_DOG_PALETTE: dict[str, RGBA] = {
    "p": (255, 120, 180, 255),  # main balloon pink
    "d": (195, 70, 130, 255),  # darker shading bottom
    "h": (255, 195, 230, 255),  # light highlight top
    "w": (255, 255, 255, 255),  # specular white
    "k": (70, 30, 60, 255),  # twist knot
    "e": (20, 20, 20, 255),  # eye
    "n": (50, 15, 35, 255),  # nose
}

BALLOON_DOG_TROT: tuple[Grid, ...] = (
    (
        "..................",
        "..................",
        ".........pp.......",
        "........pwhppp....",
        ".......ppphwpp....",
        ".......pppeepp....",
        ".......pphhnpp....",
        "......kpppkppk....",
        "..pp..ppppppppp...",
        "..phhpppppddpppp..",
        "..ppppppppppppp...",
        "...pp....pp.......",
        "...pp....pp.......",
        "...pp....pp.......",
        "..................",
        "..................",
    ),
    (
        "..................",
        "..................",
        ".........pp.......",
        "........pwhppp....",
        ".......ppphwpp....",
        ".......pppeepp....",
        ".......pphhnpp....",
        "......kpppkppk....",
        "..pp..ppppppppp...",
        "..phhpppppddpppp..",
        "..ppppppppppppp...",
        "....ppp..ppp......",
        "....ppp..ppp......",
        "....ppp..ppp......",
        "..................",
        "..................",
    ),
)


class BalloonDogView(MonsterView):
    SPRITES = {
        "balloon_dog_trot": SpriteSpec(BALLOON_DOG_TROT, BALLOON_DOG_PALETTE, outline=True),
    }
    ANCHOR = (9, 14)
    POOF_COLOR = (255, 180, 210)
