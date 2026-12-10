"""Few-shot prompt that asks an expert model for a monster's pixel art in the dungeon game's format.

The examples are the game's own wolf, troll and arrow, read from ``game/src/dungeon/render/assets``
and cut down to their look: palette, grids and the view's class attributes, without ``frame()``
or any simulation import, each after a short plan. ``build_messages`` adds one new monster's task.
"""

from __future__ import annotations

import re
from pathlib import Path

ASSETS_DIR = Path(__file__).resolve().parents[2] / "game/src/dungeon/render/assets"

# The only names a reply may import: the view bases and the pixel-art types and helpers.
ALLOWED_IMPORTS = {
    "dungeon.render.assets.base": ("MonsterView", "ProjectileView"),
    "dungeon.render.pixels": ("RGBA", "Grid", "SpriteSpec", "mirror", "overlay", "stamp"),
}
_ALLOWED_IMPORTS_TEXT = "; ".join(f"from `{m}`: {', '.join(names)}" for m, names in ALLOWED_IMPORTS.items())

SYSTEM_PROMPT = f"""\
You are a pixel artist for a small top-down dungeon game written in Python. Given a description of \
a new monster, you draw its sprites as Python data that drops into the game's asset module.

How the game draws a sprite:
- A grid is a tuple of equal-length strings, one string per row. Each character is one pixel: `.` \
is transparent and every other character is a key of the sprite's palette. Grid strings must be equal-length.
- A palette maps single lowercase letters to RGBA colours, with a short comment naming each colour. \
Shade the main colour in two or three tones (base, darker shade, lighter highlight) and add a few \
accent colours (eyes, teeth, gear).
- `SpriteSpec(frames, palette, outline)` is one sprite: `frames` is a tuple of grids played in \
order (a single pose is `(GRID,)`). With `outline=True` the game turns every transparent pixel next \
to a filled one (left, right, up or down) into a dark outline, so do not draw the outline yourself, \
and leave a transparent margin of at least one pixel wherever the figure needs its outline.
- Draw the monster facing right; the game mirrors it when it faces left. The game also flashes it \
white when hit and pulses it red before an attack, so draw neither.
- The floor is dark blue-grey (#2e323e): keep the body's colours different enough to read against it.
- Sizes are given in words, against the hero, who is about 14 pixels wide and 21 tall. As a rough \
guide to the figure itself (outline and margin not counted), first for a long figure seen from the \
side, then for an upright one:
  - tiny: about 9x8 or 8x10, under 12 pixels either way;
  - small: about 15x10 or 12x16;
  - medium, around the hero's size: about 22x15 or 16x22 (the wolf below, 27x16, is a big medium);
  - large: about 30x21 or 24x30 (the troll below, 27x28, is large);
  - huge: about 45x30 or 36x48, up to about 54 either way.
  Treat these as estimates: shapes differ, and a comparison in the description (such as "a little \
longer than the hero is tall") comes first.
- Every grid of the monster's body has the same width and height, so one anchor fits every pose. A \
pose that sits lower (a crouch) or reaches further (a lunge) moves inside that shared canvas.
- A weapon the monster holds (a bow, a club, a staff) is part of the monster's own grids, drawn in \
every pose that shows it: the game draws one sprite per monster and has no separate weapon layer. \
Ammunition seen in the hand or on the string (a nocked arrow) is drawn there with colours from the \
monster's palette; the projectile sprite is only the shot in flight. Keep the weapon inside the \
shared canvas, and place `ANCHOR` by the feet, not by the weapon.
- Projectiles and attack effects are drawn alike: each in its own small grid with its own palette, \
pointing right and centred, usually with `outline=False`, and the game turns it to the direction it \
flies or strikes. A projectile (the shot in flight) gets its own view class. An attack effect (a \
bite arc, a slash, a shockwave) shows only while a melee attack lands, so it is an entry in the \
monster's own `SPRITES`, outside the shared body canvas.

Helpers you may use, from `dungeon.render.pixels`:
- `overlay(grid, piece, x, y)`: a copy of `grid` with the small grid `piece` drawn over it, its \
top-left pixel at `(x, y)`; `.` in `piece` leaves the pixel below. Draw a held weapon or another \
part that moves between poses as its own piece and lay it over each body grid, as the troll's bow is.
- `stamp(grid, marks)`: a copy of `grid` with each `(x, y, char)` mark written over it, for a \
touch-up of a few pixels.
- `mirror(grid)`: the grid flipped left to right, e.g. to get a walk cycle's fourth frame from its \
second.
- Rows shared by several poses can live in a private `_UPPER_SNAKE` grid spread with `*`, as \
`_WOLF_TOP` is below.

What to return, in this order:

First, a short plan under the heading `Plan:`, a few bullets that settle the drawing before any \
pixel is placed:
- the canvas size every grid shares, the figure's size within it, the row its feet end on and so \
the `ANCHOR`;
- what each palette letter is for;
- which rows or parts several poses share, including a held weapon, and how they are reused (a \
shared grid, `overlay`, `mirror`);
- for each `SPRITES` entry, its frame count and what changes from the base pose, or, for an attack \
effect, its size and shape.

Then one ```python block holding only
1. imports of the names you use, and only these ({_ALLOWED_IMPORTS_TEXT});
2. the palette `<KIND>_PALETTE` and the grids, one public constant `<KIND>_<POSE>` per sprite (an \
attack effect adds its own `<KIND>_<EFFECT>_PALETTE` and grid);
3. the view class `<Kind>View(MonsterView)` with exactly three class attributes and no methods:
   - `SPRITES`: one entry per animation, pose or attack effect the description asks for, keyed \
`"<kind>_<pose>"` with the pose or effect named as the description names it;
   - `ANCHOR`: the `(x, y)` grid pixel the game places on the monster's position: centred between \
the feet, on the row just below them;
   - `POOF_COLOR`: an RGB tuple, a mid tone of the body, for the particles when it dies;
4. if the description gives the monster a projectile, its own palette, grid and \
`<Projectile>View(ProjectileView)` class with `SPRITES` (one entry keyed by the projectile's kind) \
and `PUFF_COLOR` (an RGB tuple for the particles when it hits a wall).

Write no `frame()` or other method, no other import and nothing after the code block.\
"""

TASK_TEMPLATE = "Draw the sprites for this monster. Its kind is `{kind}`.\n\n{description}"

WOLF_DESCRIPTION = """\
A wolf.
Look: a medium-sized grey wolf seen from the side, with a lighter \
grey back, darker grey legs and belly, pointed ears, a yellow eye and a tail held out behind it. \
Give it a 2-frame running animation, a crouched wind-up pose and a biting pose with its jaws open \
showing white teeth, with the same dark outline as the other monsters. While the bite lands, a \
white bite arc flashes in front of its jaws: a thin crescent taller than the wolf itself, bulging \
forward, with its tips fading to pale blue-grey, drawn pointing right with no outline.\
"""

TROLL_DESCRIPTION = """\
A troll that shoots arrows from a bow.
Look: a hulking green troll seen from the front with \
lighter green shoulders and belly, darker green hands and feet, yellow eyes, two small tusks and a brown loincloth, holding a \
wooden bow. Give it a 2-frame walking animation with the bow held low at its side, a pose with the \
bow raised and a pose with the bow drawn and an arrow nocked, with the same dark outline as the \
other monsters. The arrow is its own small, thin sprite: a brown shaft with a grey arrowhead and \
pale fletching, drawn pointing right with no outline.\
"""

WOLF_PLAN = """\
Plan:
- Canvas 30x21 for every grid. Running, the wolf fills about 27x16 (rows 2-17) and its feet end \
on row 17, so ANCHOR is (15, 18): centred under the body, one row below the feet.
- Palette: g base grey fur, d darker grey for the ears, tail, haunch, belly and legs, l lighter grey \
for the tail tip, the stripe along the back and the chest, e yellow eye, t white teeth, n black nose.
- `_WOLF_TOP` (rows 0-13: ears, head with the eye and nose, back stripe, body with a shaded haunch \
and a light chest, tail held out behind) is shared by both running frames, which differ only in the \
legs below it.
- wolf_run, 2 frames: legs spread wide front and back, then gathered under the body.
- wolf_crouch, 1 frame: head and body drop three rows and the legs fold into one short row.
- wolf_bite, 1 frame: head pushed to the right edge with the jaws apart, two teeth on each jaw, \
front legs reaching forward and back legs pushing off.
- wolf_bite_arc, 1 frame: an attack effect, so its own 10x37 grid and palette off the body canvas: \
w white arc three pixels thick, bulging right to the grid's edge at the middle rows, and p pale \
blue-grey for the four rows at each tip; no outline.\
"""

TROLL_PLAN = """\
Plan:
- Canvas 36x36 for every grid. The troll fills about 27x28 (rows 3-30) and its feet end on row 30, \
so ANCHOR is (18, 31).
- Palette: g base green skin, d dark green for the brow, mouth, chest, arm shading, hands and feet, \
l light green across the shoulders and belly and a glint on the head, e yellow eyes, c brown \
loincloth (also the nocked arrow's shaft), b bow wood, s bow string, a arrowhead, t pale tusks.
- Parts stacked per pose: `_TROLL_HEAD` (rows 0-12), then `_TROLL_BODY` (arms down) or \
`_TROLL_ARMS_UP` (right arm raised to the bow), then `_TROLL_LEGS_A` (legs apart) or \
`_TROLL_LEGS_B` (legs together). The bow moves between poses, so it is its own piece laid over the \
body with `overlay`: `_BOW` (3x15, upright with a straight string) or `_BOW_DRAWN` (10x15, string \
pulled back into a V with the arrow nocked across it).
- troll_walk, 2 frames: arms down, `_BOW` low at the right side (at (29, 14)), legs apart then \
together.
- troll_raised, 1 frame: right arm up, `_BOW` raised to the right edge (at (32, 8)).
- troll_drawn, 1 frame: as raised, with `_BOW_DRAWN` at (25, 8) so the arrow crosses row 15.
- arrow: its own 14x5 grid pointing right: pale fletching f at the tail, brown shaft b, grey head h; \
no outline at this size, and a light brown PUFF_COLOR.\
"""


def _look_only(module: str) -> str:
    """An asset module's art: from its palette down to its view class's first method."""
    lines = (ASSETS_DIR / f"{module}.py").read_text().splitlines()
    start = next((i for i, line in enumerate(lines) if "_PALETTE: dict[str, RGBA]" in line), None)
    if start is None:
        raise ValueError(f"{module}.py has no `<KIND>_PALETTE: dict[str, RGBA]` to start the art at")
    kept: list[str] = []
    in_class = False
    for line in lines[start:]:
        in_class = in_class or line.startswith("class ")
        if in_class and line.startswith("    def "):
            break
        kept.append(line)
    if not in_class:
        raise ValueError(f"{module}.py has no view class after its palette")
    return "\n".join(kept).rstrip()


def _with_imports(body: str) -> str:
    """``body`` under the imports of the asset names it uses."""
    header = ["from __future__ import annotations", ""]
    for source, names in ALLOWED_IMPORTS.items():
        used = [n for n in names if re.search(rf"\b{n}\b", body)]
        if used:
            header.append(f"from {source} import {', '.join(used)}")
    return "\n".join(header) + "\n\n" + body


def _answer(plan: str, *modules: str) -> str:
    """The expected reply: the plan, then the asset modules' combined art as one python block."""
    body = "\n\n\n".join(_look_only(m) for m in modules)
    return f"{plan}\n\n```python\n{_with_imports(body)}\n```"


def build_examples() -> list[tuple[str, str, str]]:
    """(kind, description, answer) for each few-shot example."""
    return [
        ("wolf", WOLF_DESCRIPTION, _answer(WOLF_PLAN, "wolf")),
        ("troll", TROLL_DESCRIPTION, _answer(TROLL_PLAN, "troll", "arrow")),
    ]


def build_messages(kind: str, description: str) -> list[dict[str, str]]:
    """Chat messages (system, the examples as user/assistant turns, then the task) for one monster."""
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for ex_kind, ex_description, answer in build_examples():
        task = TASK_TEMPLATE.format(kind=ex_kind, description=ex_description)
        messages += [{"role": "user", "content": task}, {"role": "assistant", "content": answer}]
    task = TASK_TEMPLATE.format(kind=kind, description=description)
    return [*messages, {"role": "user", "content": task}]

if __name__ == '__main__':
    import json
    with open('./sprites_to_generate.jsonl', 'r') as f:
        rows = [json.loads(l) for l in f]

    example = rows[30]
    messages = build_messages(example['kind'], example['description'])
    for m in messages:
        print(m['content'])
        print()