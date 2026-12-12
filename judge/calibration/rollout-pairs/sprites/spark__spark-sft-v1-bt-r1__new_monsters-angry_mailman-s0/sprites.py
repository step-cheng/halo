from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

MAILMAN_PALETTE: dict[str, RGBA] = {
    "b": (52, 92, 172, 255),  # blue uniform main
    "d": (36, 68, 128, 255),  # dark blue shading / belt
    "l": (96, 148, 210, 255),  # light blue highlight / collar
    "s": (238, 212, 178, 255),  # skin
    "k": (42, 42, 48, 255),  # eyes / mustache
    "p": (18, 18, 22, 255),  # cap visor / shoes (near black)
    "c": (44, 78, 160, 255),  # cap blue
    "t": (139, 92, 44, 255),  # satchel brown
    "u": (160, 110, 50, 255),  # satchel highlight
    "w": (245, 245, 240, 255),  # envelope white
    "r": (210, 48, 48, 255),  # red stamp / button
    "y": (224, 186, 84, 255),  # gold buttons
    "n": (60, 60, 66, 255),  # nose shadow
}

LETTER_PALETTE: dict[str, RGBA] = {
    "w": (245, 245, 240, 255),  # envelope white
    "r": (210, 48, 48, 255),  # red stamp
    "g": (180, 180, 180, 255),  # flap crease
}

MAILMAN_WALK: tuple[Grid, ...] = (
    (
        "..............................",
        "...........cccycccc...........",
        "..........cccccccccc..........",
        "..........cccccccccc..........",
        "..........cccccccccc..........",
        ".........pppppppppppp.........",
        "...........skksskks...........",
        "...........skssssks...........",
        "...........sssnnsss...........",
        "...........sskkkkss...........",
        "........bbblllbblllbbb........",
        "......bbbbtllllllllbbbbb......",
        "......ddbbbttbylbbbbbbdd......",
        "......ddbbbbbttlbbbbwwrw......",
        "......ddbbbbbbyttbbwwwwwr.....",
        "......ddbbbbbbllbtbwwwwrr.....",
        "......ddbbbbbbylbbuwwwwwwu....",
        "......ddbbbbbbllbbuuuuuuuu....",
        "......sssbbbbbylbbtttttttt....",
        "......sssbbbbbllbbtttytttt....",
        "........ddddddydddtttttttt....",
        ".........ddbbb..bbbddttttt....",
        ".........ddbbb..bbbddddddd....",
        ".........ddbbb..bbbddddddd....",
        ".........ddbbb..bbbdd.........",
        ".........ddbbb..bbbdd.........",
        ".........ddbbb..bbbdd.........",
        ".........ddbbb..bbbdd.........",
        ".........bbbbb..bbbbb.........",
        "........pppppppppppppp........",
        "........pppppppppppppp........",
        "..............................",
    ),
    (
        "..............................",
        "...........cccycccc...........",
        "..........cccccccccc..........",
        "..........cccccccccc..........",
        "..........cccccccccc..........",
        ".........pppppppppppp.........",
        "...........skksskks...........",
        "...........skssssks...........",
        "...........sssnnsss...........",
        "...........sskkkkss...........",
        "........bbblllbblllbbb........",
        "......bbbbtllllllllbbbbb......",
        "......ddbbbttbylbbbbbbdd......",
        "......ddbbbbbttlbbbbwwrw......",
        "......ddbbbbbbyttbbwwwwwr.....",
        "......ddbbbbbbllbtbwwwwrr.....",
        "......ddbbbbbbylbbuwwwwwwu....",
        "......ddbbbbbbllbbuuuuuuuu....",
        "......sssbbbbbylbbtttttttt....",
        "......sssbbbbbllbbtttytttt....",
        "........ddddddydddtttttttt....",
        "...........ddbbbbddttttttt....",
        "...........ddbbbbddddddddd....",
        "...........ddbbbbddddddddd....",
        "...........ddbbbbdd...........",
        "...........ddbddbdd...........",
        "...........ddbbbbdd...........",
        "...........ddbbbbdd...........",
        "...........bbbbbbbb...........",
        "..........pppppppppp..........",
        "..........pppppppppp..........",
        "..............................",
    ),
)

MAILMAN_WINDUP_A: Grid = (
    "..............................",
    "...........cccycccc...........",
    "..........cccccccccc..........",
    "..........cccccccccc..........",
    "..........cccccccccc..........",
    ".........pppkppppkppp.........",
    "...........skksskks...........",
    "...........skssssks...........",
    "...........sssnnsss...........",
    "...........sskkkkss...........",
    "........bbblllbblllbbb........",
    "......bbbbtllllllllbbbbb......",
    "......ddbbbttbylbbbbbbdd......",
    "......ddbbbbbttlbbbbwwrw......",
    "......ddbbbbbbyttbbwwwwwr.....",
    "......ddbbbbbbllbtbwwwwrr.....",
    ".....ssssbbbbbylbbuwwwwwwu....",
    ".....ssssbbbbbllbbuuuuuuuu....",
    ".....ssssbbbbbylbbtttttttt....",
    "........dbbbbbllbbtttytttt....",
    "........ddddddydddtttttttt....",
    "...........ddbbbbddttttttt....",
    "...........ddbbbbddddddddd....",
    "...........ddbbbbddddddddd....",
    "...........ddbbbbdd...........",
    "...........ddbbbbdd...........",
    "...........ddbbbbdd...........",
    "...........ddbbbbdd...........",
    "...........bbbbbbbb...........",
    "........pppppppppppppp........",
    "........pppppppppppppp........",
    "..............................",
)

MAILMAN_WINDUP_B: Grid = (
    "..............................",
    "...........cccycccc...........",
    "..........cccccccccc..........",
    "..........cccccccccc....wwwrw.",
    "..........cccccccccc..wwwwwww.",
    ".........pppppppppppp.wwwwwww.",
    "...........skksskks...wwwwwrw.",
    "...........skssssks...dwwwwrw.",
    "...........skkwwkks...dwwwwww.",
    "...........skkkkkks.bbbbbbb...",
    "........bbblllbblllbbbbbb.....",
    "......bbbbtllllllllbbbbbb.....",
    "......ddbbbttbylbbbbbbbbb.....",
    "......ddbbbbbttlbbbbbbbbb.....",
    "......ddbbbbbbyttbbbbbbbb.....",
    ".....sssbbbbbbllbtbwww........",
    ".....sssdbbbbbylbbuwwwuuuu....",
    ".....sssdbbbbbllbbuuuuuuuu....",
    "........dbbbbbylbbtttttttt....",
    "........dbbbbbllbbtttytttt....",
    "........ddddddydddtttttttt....",
    "...........ddbbbbddttttttt....",
    "...........ddbbbbddddddddd....",
    "...........ddbbbbddddddddd....",
    "...........ddbbbbdd...........",
    "...........ddbbbbdd...........",
    "...........ddbbbbdd...........",
    "...........ddbbbbdd...........",
    "...........bbbbbbbb...........",
    "........pppppppppppppp........",
    "........pppppppppppppp........",
    "..............................",
)

ENVELOPE: Grid = (
    "wwwwwwwwwwww",
    "wggggggggggw",
    "wgwwwwrrwwwg",
    "wgwwwwrrwwwg",
    "wgwwggggwwwg",
    "wggggggggggw",
    "wwwwwwwwwwww",
    "............",
)


class MailmanView(MonsterView):
    SPRITES = {
        "mailman_walk": SpriteSpec(MAILMAN_WALK, MAILMAN_PALETTE, outline=True),
        "mailman_windup_a": SpriteSpec((MAILMAN_WINDUP_A,), MAILMAN_PALETTE, outline=True),
        "mailman_windup_b": SpriteSpec((MAILMAN_WINDUP_B,), MAILMAN_PALETTE, outline=True),
    }
    ANCHOR = (15, 31)
    POOF_COLOR = (80, 120, 180)


class LetterView(ProjectileView):
    SPRITES = {
        "letter": SpriteSpec((ENVELOPE,), LETTER_PALETTE, outline=False),
    }
    PUFF_COLOR = (220, 220, 210)
