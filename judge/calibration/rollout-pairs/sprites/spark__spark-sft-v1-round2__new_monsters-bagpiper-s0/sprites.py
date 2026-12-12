from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

BAGPIPER_PALETTE: dict[str, RGBA] = {
    "g": (62, 152, 62, 255),  # kilt green bright
    "d": (42, 112, 42, 255),  # kilt dark
    "l": (92, 182, 92, 255),  # kilt highlight
    "w": (232, 232, 228, 255),  # shirt white
    "s": (220, 190, 160, 255),  # skin
    "f": (240, 215, 185, 255),  # face
    "b": (172, 132, 82, 255),  # bagpipe bag tan
    "p": (138, 96, 50, 255),  # pipe wood
    "h": (88, 68, 44, 255),  # hat/hair brown
    "k": (28, 28, 32, 255),  # shoes black
    "e": (250, 250, 245, 255),  # eye white
    "r": (200, 90, 90, 255),  # cheek
    "y": (220, 200, 120, 255),  # pipe shine
}

DRONE_NOTE_PALETTE: dict[str, RGBA] = {
    "n": (230, 215, 120, 255),  # note head / stem
    "w": (255, 255, 240, 255),  # highlight
    "b": (60, 60, 70, 255),  # outline accent
    "g": (90, 160, 90, 255),  # faint green glow for bagpiper theme
}

BAGPIPER_WALK: tuple[Grid, ...] = (
    (
        "................................",
        "................................",
        "................................",
        "..............hhhh..............",
        ".............hhhhhh.............",
        ".............hffffh.............",
        ".............hffffh.............",
        ".............hfeefh.............",
        ".............hffffh.............",
        "..............hhhh..............",
        "...........wwssssww.............",
        "..........wwswwwsww.............",
        "..........wwswwwsww.............",
        ".........wwsswwwwssww...........",
        ".........wwsbbbbbsbww...........",
        ".........wwsbbbbbsbww...........",
        ".........wwsswwwwssww...........",
        "....gggggggggggggggggggggggg....",
        "....gdgdgdgdgdgdgdgdgdgdgdgd....",
        "....gggggggggggggggggggggggg....",
        "....gdgdgdgdgdgdgdgdgdgdgdgd....",
        "....gggggggggggggggggggggggg....",
        "....gdgdgdgdgdgdgdgdgdgdgdgd....",
        ".....sss......sss...............",
        "....sssss....sssss..............",
        "....sssss....sssss..............",
        "....kkkk.....kkkk...............",
        "....kkkk.....kkkk...............",
        "................................",
        "................................",
    ),
    (
        "................................",
        "................................",
        "................................",
        "..............hhhh..............",
        ".............hhhhhh.............",
        ".............hffffh.............",
        ".............hffffh.............",
        ".............hfeefh.............",
        ".............hffffh.............",
        "..............hhhh..............",
        "...........wwssssww.............",
        "..........wwswwwsww.............",
        "..........wwswwwsww.............",
        ".........wwsswwwwssww...........",
        ".........wwsbbbbbsbww...........",
        ".........wwsbbbbbsbww...........",
        ".........wwsswwwwssww...........",
        "....gggggggggggggggggggggggg....",
        "....gdgdgdgdgdgdgdgdgdgdgdgd....",
        "....gggggggggggggggggggggggg....",
        "....gdgdgdgdgdgdgdgdgdgdgdgd....",
        "....gggggggggggggggggggggggg....",
        "....gdgdgdgdgdgdgdgdgdgdgdgd....",
        "......sss......sss..............",
        ".....sssss....sssss.............",
        ".....sssss....sssss.............",
        ".....kkkk.....kkkk..............",
        ".....kkkk.....kkkk..............",
        "................................",
        "................................",
    ),
)

BAGPIPER_PUFF: Grid = (
    "................................",
    "................................",
    "................................",
    "..............hhhh..............",
    ".............hhhhhh.............",
    "............hffffffh............",
    "............hffffffh............",
    "............hfeeeefh............",
    "............hffrrffh............",
    ".............hhhhhh.............",
    "...........wwssssww.............",
    "..........wwswwwsww.............",
    "..........wwswwwsww.............",
    ".........wwsswwwwssww...........",
    ".........wwsbbbbbsbww...........",
    "........wwssbbbbbssww...........",
    ".........wwsswwwwssww...........",
    "....gggggggggggggggggggggggg....",
    "....gdgdgdgdgdgdgdgdgdgdgdgd....",
    "....gggggggggggggggggggggggg....",
    "....gdgdgdgdgdgdgdgdgdgdgdgd....",
    "....gggggggggggggggggggggggg....",
    "....gdgdgdgdgdgdgdgdgdgdgdgd....",
    ".....sss......sss...............",
    "....sssss....sssss..............",
    "....sssss....sssss..............",
    "....kkkk.....kkkk...............",
    "....kkkk.....kkkk...............",
    "................................",
    "................................",
)

BAGPIPER_PLAY: Grid = (
    "................................",
    "................................",
    "................ppy.............",
    "..............hhhhppy...........",
    ".............hhhhhhppy..........",
    ".............hffffhppy..........",
    ".............hffffhpp...........",
    ".............hfeefhpp...........",
    ".............hffffhpp...........",
    "..............hhhhpp............",
    "...........wwsssswwpp...........",
    "..........wwswwwswwpp...........",
    "..........wwswwwswwpp...........",
    ".........wwsswwwwsswwp..........",
    ".........wwsbbbbbsbwwp..........",
    ".........wwsbbbbbsbwwp..........",
    ".........wwsswwwwsswwp..........",
    "....gggggggggggggggggggggggg....",
    "....gdgdgdgdgdgdgdgdgdgdgdgd....",
    "....gggggggggggggggggggggggg....",
    "....gdgdgdgdgdgdgdgdgdgdgdgd....",
    "....gggggggggggggggggggggggg....",
    "....gdgdgdgdgdgdgdgdgdgdgdgd....",
    ".....sss......sss...............",
    "....sssss....sssss..............",
    "....sssss....sssss..............",
    "....kkkk.....kkkk...............",
    "....kkkk.....kkkk...............",
    "................................",
    "................................",
)

DRONE_NOTE: Grid = (
    "....n....",
    "....n....",
    "....n....",
    "...nn....",
    "..nnn....",
    "..nnn....",
    "..nnn....",
    ".nnnnn...",
    ".nnnnn...",
)


class BagpiperView(MonsterView):
    SPRITES = {
        "bagpiper_walk": SpriteSpec(BAGPIPER_WALK, BAGPIPER_PALETTE, outline=True),
        "bagpiper_puff": SpriteSpec((BAGPIPER_PUFF,), BAGPIPER_PALETTE, outline=True),
        "bagpiper_play": SpriteSpec((BAGPIPER_PLAY,), BAGPIPER_PALETTE, outline=True),
    }
    ANCHOR = (16, 29)
    POOF_COLOR = (90, 170, 90)


class DroneNoteView(ProjectileView):
    SPRITES = {
        "drone_note": SpriteSpec((DRONE_NOTE,), DRONE_NOTE_PALETTE, outline=True),
    }
    PUFF_COLOR = (210, 200, 110)
