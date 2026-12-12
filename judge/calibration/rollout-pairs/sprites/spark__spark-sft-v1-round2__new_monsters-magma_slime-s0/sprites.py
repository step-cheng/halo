from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

MAGMA_SLIME_PALETTE: dict[str, RGBA] = {
    "c": (46, 32, 28, 255),  # dark cracked crust
    "o": (255, 130, 32, 255),  # glowing orange cracks
    "r": (255, 90, 20, 255),  # bright crack centre
    "y": (255, 235, 88, 255),  # yellow core
    "w": (255, 255, 255, 255),  # white-hot eyes
}

MAGMA_SLIME_SLIDE: tuple[Grid, ...] = (
    (
        "........................",
        "........................",
        "........................",
        "............c...........",
        ".......ccccccccccc......",
        "......ccocccoccoccc.....",
        "....ccccwcocoocwccccc...",
        "...ccccccooooooccccccc..",
        "...ccccococoocococcccc..",
        "...ccccocccyyyccoccccc..",
        "..ccccccoccyyycoccccccc.",
        "...ccccccccccccccccccc..",
        "...ccccccccccccccccccc..",
        "...ccccccccccccccccccc..",
        "....ccccccccccccccccc...",
        "......ccccccccccccc.....",
        ".......ccccccccccc......",
        "............c...........",
        "........................",
    ),
    (
        "........................",
        "........................",
        "........................",
        "............c...........",
        ".......ccccccccccc......",
        "......ccooccocooccc.....",
        "....ccccwcocoocwccccc...",
        "...ccccccooooooccccccc..",
        "...ccccococoycococcccc..",
        "...ccccocccyyyccoccccc..",
        "..ccccccoccyyycoccccccc.",
        "...ccccccccccccccccccc..",
        "...ccccccccccccccccccc..",
        "...ccccccccccccccccccc..",
        "....ccccccccccccccccc...",
        "......ccccccccccccc.....",
        ".......ccccccccccc......",
        "............c...........",
        "........................",
    ),
)

MAGMA_WINDUP: Grid = (
    "........................",
    "........................",
    "........................",
    "............c...........",
    ".......cccccoccccc......",
    "......ccoccooococcc.....",
    "....ccccwcocoocwccccc...",
    "...ccccccooorooccccccc..",
    "...ccccococyryococcccc..",
    "...ccccoccyyyyycoccccc..",
    "..ccccccocyyyyyoccccccc.",
    "...ccccccccccccccccccc..",
    "...ccccccccccccccccccc..",
    "...ccccccccccccccccccc..",
    "....ccccccccccccccccc...",
    "......ccccccccccccc.....",
    ".......ccccccccccc......",
    "............c...........",
    "........................",
)

MAGMA_ERUPT: Grid = (
    "........................",
    "........................",
    "............o...........",
    "............c...........",
    ".......ccccccccccc......",
    "....o.ccocccoccoccco....",
    "....ccccwcocoocwccccc...",
    "...ccccccooorooccccccc..",
    ".o.ccccococorcococcccco.",
    "...ccccoccyyyyycoccccc..",
    "..ccccccocyyyyyoccccccc.",
    "...ccccccccccccccccccc..",
    "...ccccccccccccccccccc..",
    "...ccccccccccccccccccc..",
    "....ccccccccccccccccc...",
    "......ccccccccccccc.....",
    ".......ccccccccccc......",
    "............c...........",
    "........................",
)


class MagmaSlimeView(MonsterView):
    SPRITES = {
        "magma_slime_slide": SpriteSpec(MAGMA_SLIME_SLIDE, MAGMA_SLIME_PALETTE, outline=True),
        "magma_slime_windup": SpriteSpec((MAGMA_WINDUP,), MAGMA_SLIME_PALETTE, outline=True),
        "magma_slime_erupt": SpriteSpec((MAGMA_ERUPT,), MAGMA_SLIME_PALETTE, outline=True),
    }
    ANCHOR = (12, 18)
    POOF_COLOR = (255, 140, 40)
