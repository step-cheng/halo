from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

MECH_WALKER_PALETTE: dict[str, RGBA] = {
    "s": (148, 162, 172, 255),  # steel mid
    "d": (78, 88, 98, 255),  # dark steel
    "l": (192, 204, 212, 255),  # highlight
    "r": (220, 40, 30, 255),  # red visor
    "y": (235, 210, 20, 255),  # hazard yellow
    "k": (22, 22, 24, 255),  # hazard black / joint
    "c": (110, 118, 128, 255),  # cannon
    "p": (190, 192, 200, 255),  # piston silver
}

CANNON_SHELL_PALETTE: dict[str, RGBA] = {
    "g": (150, 156, 166, 255),  # grey body
    "d": (70, 76, 86, 255),  # dark base / tip
    "l": (200, 204, 212, 255),  # highlight
}

MECH_WALK: tuple[Grid, ...] = (
    (
        "....................................",
        "....................................",
        "....................................",
        ".................sllllllllllls......",
        "................sslllllllllllss.....",
        "................sssssssssssssss.....",
        "................sssssssssssssss.....",
        "................sssssssssssssss.....",
        "................ssrrrrrrrrrrsss.....",
        "................ssddddddddddsss.....",
        "................sssssssssssssss.....",
        "..........cccccccccccccckddssss.....",
        "..........cccccccccccccckddssss.....",
        "................sssssssssssssss.....",
        "..............ddddddddddddddddd.....",
        "..............dkyykkyykkyykkyyd.....",
        "..............dkyykkyykkyykkyyd.....",
        "..............dkyykkyykkyykkyyd.....",
        "..............ddddddddddddddddd.....",
        "................k.......k...........",
        "...............p.........p..........",
        "..............p...........p.........",
        "..............p...........p.........",
        ".............p.............p........",
        "............k...............k.......",
        "............sp.............ps.......",
        "............sp.............ps.......",
        ".............sp...........ps........",
        ".............sp...........ps........",
        ".............sp...........ps........",
        "..............sp.........ps.........",
        "............sssss.......sssss.......",
        "............ddddd.......ddddd.......",
        "....................................",
    ),
    (
        "....................................",
        "....................................",
        "....................................",
        ".................sllllllllllls......",
        "................sslllllllllllss.....",
        "................sssssssssssssss.....",
        "................sssssssssssssss.....",
        "................sssssssssssssss.....",
        "................ssrrrrrrrrrrsss.....",
        "................ssddddddddddsss.....",
        "................sssssssssssssss.....",
        "..........cccccccccccccckddssss.....",
        "..........cccccccccccccckddssss.....",
        "................sssssssssssssss.....",
        "..............ddddddddddddddddd.....",
        "..............dkyykkyykkyykkyyd.....",
        "..............dkyykkyykkyykkyyd.....",
        "..............dkyykkyykkyykkyyd.....",
        "..............ddddddddddddddddd.....",
        "................k.......k...........",
        "...............ps.......sp..........",
        "..............ps.........p..........",
        "..............ps.........p..........",
        ".............ps..........ps.........",
        "..............k...........k.........",
        "..............sp.........ps.........",
        "..............sp.........ps.........",
        "...............sp.......ps..........",
        "...............sp.......ps..........",
        "...............sp.......ps..........",
        "................sp.....ps...........",
        "..............sssss...sssss.........",
        "..............ddddd...ddddd.........",
        "....................................",
    ),
)

MECH_BRACED: Grid = (
    "....................................",
    "....................................",
    "....................................",
    "....................................",
    "....................................",
    "....................................",
    ".................sllllllllllls......",
    "................sslllllllllllss.....",
    "................sssssssssssssss.....",
    "................sssssssssssssss.....",
    "................sssssssssssssss.....",
    "................ssrrrrrrrrrrsss.....",
    "................ssddddddddddsss.....",
    "................sssssssssssssss.....",
    "..........cccccccccccccckddssss.....",
    "..........cccccccccccccckddssss.....",
    "................sssssssssssssss.....",
    "..............ddddddddddddddddd.....",
    "..............dkyykkyykkyykkyyd.....",
    "..............dkyykkyykkyykkyyd.....",
    "..............dkyykkyykkyykkyyd.....",
    "..............ddddddddddddddddd.....",
    "................k.......k...........",
    "..............sp.........ps.........",
    "............ppp...........ppp.......",
    "...........ps...............sp......",
    "..........k...................k.....",
    "..........sp.................ps.....",
    "...........sp...............ps......",
    "...........sp...............ps......",
    "...........sp...............ps......",
    "..........sssss...........sssss.....",
    "..........ddddd...........ddddd.....",
    "....................................",
)

CANNON_SHELL: Grid = (
    "..............",
    "....gggg......",
    "..gggggggg....",
    ".ggggggggggg..",
    ".ggggggggggggd",
    ".ggggggggggggd",
    ".ggggggggggg..",
    "..gggggggg....",
    "....gggg......",
    "..............",
)


class MechWalkerView(MonsterView):
    SPRITES = {
        "mech_walker_walk": SpriteSpec(MECH_WALK, MECH_WALKER_PALETTE, outline=True),
        "mech_walker_braced": SpriteSpec((MECH_BRACED,), MECH_WALKER_PALETTE, outline=True),
    }
    ANCHOR = (18, 33)
    POOF_COLOR = (160, 170, 180)


class CannonShellView(ProjectileView):
    SPRITES = {
        "cannon_shell": SpriteSpec((CANNON_SHELL,), CANNON_SHELL_PALETTE, outline=True),
    }
    PUFF_COLOR = (140, 150, 160)
