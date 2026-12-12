from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

GRUMPY_PALETTE: dict[str, RGBA] = {
    "h": (232, 214, 176, 255),  # bald head skin
    "e": (40, 40, 40, 255),  # eye
    "m": (250, 250, 245, 255),  # white moustache
    "c": (124, 84, 46, 255),  # brown cardigan
    "d": (90, 62, 36, 255),  # dark cardigan shading
    "l": (148, 108, 68, 255),  # cardigan highlight
    "p": (108, 112, 124, 255),  # trousers grey
    "k": (82, 84, 92, 255),  # trousers dark
    "u": (110, 84, 48, 255),  # slippers
    "w": (166, 134, 82, 255),  # cane wood light
    "b": (118, 90, 54, 255),  # cane wood dark / tip
    "n": (210, 190, 160, 255),  # nose / skin shadow
}

GRUMPY_OLD_MAN_WALK: tuple[Grid, ...] = (
    (
        "..........................",
        "..........................",
        "..........hhhhhh..........",
        "........hhhhhhhhhh........",
        ".......hhhhhhhhhhhh.......",
        ".......hhhehhhhhehh.......",
        ".......hhhhhnnhhhhh.......",
        ".......hmmhhhhhhmmh.......",
        "........hmmmhhmmmh........",
        ".........hhhhhhhh.........",
        "........clcccccclc........",
        ".......ccccclcccccc.......",
        ".......ccccccclccccw......",
        "......cccccccclccccw......",
        "......ccclccccccclcw......",
        "......ccclccccccclcw......",
        "......ccclccccccclcw......",
        "......cccccccccccccw......",
        "......dccccccccccccw......",
        ".......ccccccccccccw......",
        "........pppp..pppp.b......",
        "........pppp..pppp........",
        "........pppp..pppp........",
        "........kppp..pppk........",
        "........uuuu..uuuu........",
        "..........................",
    ),
    (
        "..........................",
        "..........................",
        "..........hhhhhh..........",
        "........hhhhhhhhhh........",
        ".......hhhhhhhhhhhh.......",
        ".......hhhehhhhhehh.......",
        ".......hhhhhnnhhhhh.......",
        ".......hmmhhhhhhmmh.......",
        "........hmmmhhmmmh........",
        ".........hhhhhhhh.........",
        "........clcccccclc........",
        ".......ccccclcccccc.......",
        ".......ccccccclccccw......",
        "......cccccccclccccw......",
        "......ccclccccccclcw......",
        "......ccclccccccclcw......",
        "......ccclccccccclcw......",
        "......cccccccccccccw......",
        "......dccccccccccccw......",
        ".......ccccccccccccw......",
        "........pppp..pppp.b......",
        ".........ppp..ppp.........",
        ".........ppp..ppp.........",
        "........kppp..pppk........",
        "........uuuu..uuuu........",
        "..........................",
    ),
)

GRUMPY_OLD_MAN_SHAKE: tuple[Grid, ...] = (
    (
        "..........................",
        "..........................",
        "..........hhhhhh..........",
        "........hhhhhhhhhh........",
        ".......hhhhhhhhhhhh.......",
        ".......hhhehhhhhehh.......",
        ".......hhhhhnnhhhhh.......",
        ".......hmmhhhhhhmmh.......",
        "........hmmmhhmmmh........",
        ".........hhhhhhhh.........",
        "........clcccccclc........",
        ".......ccccclcccccc.......",
        ".......ccccccclccccw......",
        "......cccccccclcccwc......",
        "......ccclccccccclwc......",
        "......ccclccccccclwc......",
        "......ccclccccccclwc......",
        "......ccccccccccccbc......",
        "......dccccccccccccd......",
        ".......cccccccccccc.......",
        "........pppp..pppp........",
        "........pppp..pppp........",
        "........pppp..pppp........",
        "........kppp..pppk........",
        "........uuuu..uuuu........",
        "..........................",
    ),
    (
        "..........................",
        "..........................",
        "..........hhhhhh..........",
        "........hhhhhhhhhh........",
        ".......hhhhhhhhhhhh.......",
        ".......hhhehhhhhehh.......",
        ".......hhhhhnnhhhhh.......",
        ".......hmmhhhhhhmmh.......",
        "........hmmmhhmmmh........",
        ".........hhhhhhhh.........",
        "........clcccccclc........",
        ".......ccccclcccccc.......",
        ".......ccccccclcccc..w....",
        "......cccccccclcccccw.....",
        "......ccclccccccclccw.....",
        "......ccclccccccclccw.....",
        "......ccclccccccclccw.....",
        "......ccccccccccccccb.....",
        "......dccccccccccccd......",
        ".......cccccccccccc.......",
        "........pppp..pppp........",
        "........pppp..pppp........",
        "........pppp..pppp........",
        "........kppp..pppk........",
        "........uuuu..uuuu........",
        "..........................",
    ),
)

GRUMPY_WHACK: Grid = (
    "..........................",
    "..........................",
    "..........hhhhhh..........",
    "........hhhhhhhhhh........",
    ".......hhhhhhhhhhhh.......",
    ".......hhhehhhhhehh.......",
    ".......hhhhhnnhhhhh.......",
    ".......hmmhhhhhhmmh.......",
    "........hmmmhhmmmh........",
    ".........hhhhhhhh.........",
    "........clcccccclc........",
    ".......ccccclcccccc.......",
    ".......ccccccclcccc.......",
    "......cccccccclccccc......",
    "......ccclccccccclccwwwwb.",
    "......ccclccccccclcc......",
    "......ccclccccccclcc......",
    "......cccccccccccccc......",
    "......dccccccccccccd......",
    ".......cccccccccccc.......",
    "........pppp..pppp........",
    "........pppp..pppp........",
    "........pppp..pppp........",
    "........kppp..pppk........",
    "........uuuu..uuuu........",
    "..........................",
)


class GrumpyOldManView(MonsterView):
    SPRITES = {
        "grumpy_old_man_walk": SpriteSpec(GRUMPY_OLD_MAN_WALK, GRUMPY_PALETTE, outline=True),
        "grumpy_old_man_shake": SpriteSpec(GRUMPY_OLD_MAN_SHAKE, GRUMPY_PALETTE, outline=True),
        "grumpy_old_man_whack": SpriteSpec((GRUMPY_WHACK,), GRUMPY_PALETTE, outline=True),
    }
    ANCHOR = (13, 26)
    POOF_COLOR = (150, 130, 110)
