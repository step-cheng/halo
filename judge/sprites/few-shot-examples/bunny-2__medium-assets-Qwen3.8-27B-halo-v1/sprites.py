from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

BUNNY_PALETTE: dict[str, RGBA] = {
    "w": (250, 248, 244, 255),  # fur
    "p": (244, 164, 184, 255),  # pink (inner ears, nose)
    "e": (24, 22, 28, 255),  # eye
    "d": (206, 204, 212, 255),  # darker hind foot
}

BUNNY_HOP: tuple[Grid, ...] = (
    (
        ".........w.w",
        "........wpwp",
        "........wpwp",
        "........wppw",
        ".......wwwww",
        "ww.....wweww",
        "ww.....wwwwp",
        "wwwwwwwwwww.",
        ".wwwwwwwwww.",
        ".wwwwwwwwww.",
        "..wwwwwwww..",
        "..ddd..www..",
    ),
    (
        "........wpwp",
        "........wpwp",
        "........wppw",
        ".......wwwww",
        "ww.....wweww",
        "ww.....wwwwp",
        "wwwwwwwwwww.",
        ".wwwwwwwwww.",
        ".wwwwwwwwww.",
        "..wwwwwwww..",
        "..dd...www..",
        "............",
    ),
)


class BunnyView(MonsterView):
    SPRITES = {
        "bunny_hop": SpriteSpec(BUNNY_HOP, BUNNY_PALETTE, outline=True),
    }
    ANCHOR = (6, 11)
    POOF_COLOR = (240, 240, 245)
