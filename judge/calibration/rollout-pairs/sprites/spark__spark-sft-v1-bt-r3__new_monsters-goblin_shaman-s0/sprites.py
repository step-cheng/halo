from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

GOBLIN_SHAMAN_PALETTE: dict[str, RGBA] = {
    "g": (88, 158, 88, 255),  # green skin
    "d": (62, 110, 62, 255),  # dark green shadow
    "w": (235, 228, 210, 255),  # skull bone
    "k": (28, 18, 18, 255),  # eye socket dark
    "h": (205, 185, 140, 255),  # horn
    "f": (168, 142, 108, 255),  # fur light
    "u": (122, 98, 70, 255),  # fur dark patch
    "n": (210, 180, 90, 255),  # beads yellow
    "c": (160, 50, 50, 255),  # beads red
    "s": (92, 68, 32, 255),  # staff wood
    "y": (255, 230, 110, 255),  # flame yellow
    "o": (255, 140, 30, 255),  # flame orange
    "r": (210, 60, 20, 255),  # flame red
}

GOBLIN_FIREBALL_PALETTE: dict[str, RGBA] = {
    "y": (255, 230, 110, 255),  # yellow core
    "o": (255, 150, 30, 255),  # orange
    "r": (210, 60, 20, 255),  # red edge
    "w": (255, 255, 220, 255),  # white hot centre
}

GOBLIN_SHAMAN_WALK: tuple[Grid, ...] = (
    (
        ".................",
        ".......y.........",
        "......yoy........",
        "......yor........",
        ".......ss........",
        ".......ss........",
        "...hh.wwwww.hh...",
        "..hh.wkwkw..hh...",
        "....wwwwwwwww....",
        ".....ggggggg.....",
        "....ffgggggff....",
        "....fudgggdduf...",
        "....fuunccnuuf...",
        "....fuggggguf....",
        "....fuggggguf....",
        "....fuggggguf....",
        "....ffuuuuuff....",
        "....ff.....ff....",
        ".....gg...gg.....",
        ".................",
        ".................",
        ".................",
    ),
    (
        ".................",
        ".......y.........",
        "......yoy........",
        "......yoy........",
        ".......ss........",
        ".......ss........",
        "...hh.wwwww.hh...",
        "..hh.wkwkw..hh...",
        "....wwwwwwwww....",
        ".....ggggggg.....",
        "....ffgggggff....",
        "....fudgggdduf...",
        "....fuunccnuuf...",
        "....fuggggguf....",
        "....fuggggguf....",
        "....fuggggguf....",
        "....ffuuuuuff....",
        "...ff.......ff...",
        "....gg.....gg....",
        ".................",
        ".................",
        ".................",
    ),
)

GOBLIN_SHAMAN_CAST: Grid = (
    ".......yoy.......",
    "......yrooy......",
    ".......yor.......",
    ".......sss.......",
    ".......sss.......",
    ".......sss.......",
    "...hh.wwwww.hh...",
    "..hh.wkwkw..hh...",
    "....wwwwwwwww....",
    ".....ggggggg.....",
    "....ffgggggff....",
    "....fudgggdduf...",
    "....fuunccnuuf...",
    "....fuggggguf....",
    "....fuggggguf....",
    "....fuggggguf....",
    "....ffuuuuuff....",
    "....ff.....ff....",
    ".....gg...gg.....",
    ".................",
    ".................",
    ".................",
)

GOBLIN_FIREBALL: tuple[Grid, ...] = (
    (
        "...yyy...",
        "..yoroy..",
        ".yororoy.",
        ".yowwow..",
        ".yororoy.",
        "..yoroy..",
        "...yyy...",
    ),
    (
        "...yyy...",
        "..yrooy..",
        ".yrooor..",
        ".yowwowy.",
        ".yrooor..",
        "..yrooy..",
        "...yyy...",
    ),
)


class GoblinShamanView(MonsterView):
    SPRITES = {
        "goblin_shaman_walk": SpriteSpec(GOBLIN_SHAMAN_WALK, GOBLIN_SHAMAN_PALETTE, outline=True),
        "goblin_shaman_cast": SpriteSpec((GOBLIN_SHAMAN_CAST,), GOBLIN_SHAMAN_PALETTE, outline=True),
    }
    ANCHOR = (8, 19)
    POOF_COLOR = (140, 190, 120)


class GoblinFireballView(ProjectileView):
    SPRITES = {
        "goblin_fireball": SpriteSpec(GOBLIN_FIREBALL, GOBLIN_FIREBALL_PALETTE, outline=True),
    }
    PUFF_COLOR = (255, 160, 40)
