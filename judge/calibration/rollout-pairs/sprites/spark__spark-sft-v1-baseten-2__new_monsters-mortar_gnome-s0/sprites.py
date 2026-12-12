from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

MORTAR_GNOME_PALETTE: dict[str, RGBA] = {
    "r": (220, 30, 30, 255),  # hat red
    "R": (160, 20, 20, 255),  # dark red / hat shade
    "f": (242, 210, 170, 255),  # face skin
    "w": (240, 240, 240, 255),  # beard white
    "b": (70, 100, 180, 255),  # clothes blue
    "B": (45, 70, 140, 255),  # dark blue
    "g": (140, 140, 150, 255),  # cannon grey
    "k": (40, 40, 48, 255),  # cannon dark tip
    "e": (30, 30, 40, 255),  # eye
    "y": (110, 80, 30, 255),  # belt brown
}

GNOME_BOMB_PALETTE: dict[str, RGBA] = {
    "k": (22, 22, 28, 255),  # bomb black
    "h": (70, 70, 78, 255),  # highlight grey
    "f": (140, 110, 50, 255),  # fuse brown
    "y": (255, 230, 120, 255),  # spark yellow
    "o": (255, 160, 40, 255),  # spark orange
    "r": (40, 40, 48, 255),  # dark outline via palette
}

GNOME_WALK: tuple[Grid, ...] = (
    (
        "................",
        ".......rr.......",
        "......rrrr......",
        ".....rrrrrr.....",
        "....rrrrrrrr....",
        "....rfffffRr....",
        "....rffefeRr....",
        "....rfffffRr....",
        ".....wwwwww.....",
        "....wwwwwwwggk..",
        "....bbbbbbbggk..",
        "....bBBBBBbggk..",
        "....bBBBBBbb....",
        "....bbbbbbbb....",
        ".....byyyyb.....",
        ".....b..b.......",
        "....bbb..bbb....",
        "................",
    ),
    (
        "................",
        ".......rr.......",
        "......rrrr......",
        ".....rrrrrr.....",
        "....rrrrrrrr....",
        "....rfffffRr....",
        "....rffefeRr....",
        "....rfffffRr....",
        ".....wwwwww.....",
        "....wwwwwwwggk..",
        "....bbbbbbbggk..",
        "....bBBBBBbggk..",
        "....bBBBBBbb....",
        "....bbbbbbbb....",
        ".....byyyyb.....",
        ".....bb..bb.....",
        "....bbb..bbb....",
        "................",
    ),
)

GNOME_WINDUP: Grid = (
    "................",
    ".......rr.......",
    "......rrrr......",
    ".....rrrrrr.....",
    "....rrrrrrrr....",
    "....rfffffRr....",
    "....rffefeRr....",
    "....rfffffRr....",
    ".....wwwwww.....",
    "....wwwwwwww....",
    "....bbbbbbgggggk",
    "....bBBBBBgggggk",
    "....bBBBBBbb....",
    "....bbbbbbbb....",
    ".....byyyyb.....",
    ".....b..b.......",
    ".....bb..bb.....",
    "................",
)

GNOME_BOMB: Grid = (
    ".....y......",
    ".....f......",
    ".....f......",
    "...kkkkk....",
    "..kkkkkkk...",
    "..kkhhkkk...",
    ".kkkkkkkkk..",
    ".kkkkkkkkk..",
    ".kkkkkkkkk..",
    "..kkkkkkk...",
    "..kkkkkkk...",
    "...kkkkk....",
)


class MortarGnomeView(MonsterView):
    SPRITES = {
        "mortar_gnome_walk": SpriteSpec(GNOME_WALK, MORTAR_GNOME_PALETTE, outline=True),
        "mortar_gnome_windup": SpriteSpec((GNOME_WINDUP,), MORTAR_GNOME_PALETTE, outline=True),
    }
    ANCHOR = (8, 17)
    POOF_COLOR = (120, 140, 180)


class GnomeBombView(ProjectileView):
    SPRITES = {
        "gnome_bomb": SpriteSpec((GNOME_BOMB,), GNOME_BOMB_PALETTE, outline=False),
    }
    PUFF_COLOR = (80, 70, 60)
