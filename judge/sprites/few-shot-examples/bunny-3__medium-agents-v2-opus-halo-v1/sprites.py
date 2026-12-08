from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

BUNNY_PALETTE: dict[str, RGBA] = {
    "w": (240, 240, 234, 255),  # fur
    "s": (192, 194, 208, 255),  # fur shading
    "t": (255, 255, 255, 255),  # tail
    "p": (238, 148, 170, 255),  # inner ears, nose
    "k": (16, 14, 20, 255),  # eye
}

BUNNY_HOP: tuple[Grid, ...] = (
    (
        "............",
        ".....wp.wp..",
        ".....wp.wp..",
        ".....wp.wp..",
        "......wwww..",
        "......wwkwp.",
        "..wwwwwwww..",
        ".ttswwwwww..",
        ".ttswwwww...",
        "..sswwwss...",
        "...ss..ss...",
        "............",
    ),
    (
        "............",
        "....wp.wp...",
        ".....wp.wp..",
        "......wpwp..",
        "......wwww..",
        "..wwwwwwkwp.",
        ".ttswwwwww..",
        ".ttswwwwss..",
        "..ssswss....",
        ".ss......ss.",
        "............",
        "............",
    ),
)


class BunnyView(MonsterView):
    SPRITES = {
        "bunny_hop": SpriteSpec(BUNNY_HOP, BUNNY_PALETTE, outline=True),
    }
    ANCHOR = (6, 11)
    POOF_COLOR = (240, 240, 234)
