"""What the sprite judges see and how they are asked: a monster's or weapon's sprite sheet, the judging instructions
for each and one pairwise call to OpenRouter's Decisions API, which answers P(A) and P(B).

A leaf on the standard library and ``requests``: the calibration scripts under ``judge/`` load it by path, outside
the ``halo`` package, the way the grader loads ``probe_lib``."""

from __future__ import annotations

import base64
import logging
import random
import struct
import time
import zlib
from dataclasses import dataclass
from typing import Any, Literal

import requests

logger = logging.getLogger(__name__)

DECISIONS_URL = "https://openrouter.ai/api/alpha/decisions"
RETRY_STATUS = frozenset({408, 409, 429, 500, 502, 503, 504})
MAX_ATTEMPTS = 6
REQUEST_SECONDS = 300
# chosen on the 40 labelled rollout pairs: 85% and 84% of calls agree, position shift -0.01 and +0.03
REWARD_JUDGES = ("microsoft/microsoft-decision-1.1", "perplexity/pplx-decider-v1.2")

SCALE = 14  # image pixels per sprite pixel
MARGIN = SCALE  # checkerboard around each animation, so no sprite touches a separator
CHECKER_CELL = 8  # smaller than a sprite pixel, so the background never reads as part of the art
CHECKER = ((255, 255, 255, 255), (204, 204, 204, 255))
SEPARATOR = (88, 88, 88, 255)  # dark grey, apart from the near-black outline every sprite has
SEPARATOR_PX = 4

MONSTER_TASK = f"""You are a judge for pixel art sprites, focusing on monsters.

The sprites are small pixel art for a top-down dungeon game, usually 10 to 50 pixels on a side. \
Each image is enlarged {SCALE}x, so one sprite pixel is a {SCALE}x{SCALE} block, and the white \
and grey checkerboard behind the sprites marks transparent pixels. Judge them as small pixel art, \
where a couple pixels can be an eye or a claw, not as detailed illustrations, and do not mark them \
down for being blocky. For scale, the controllable hero in the game is about 14 pixels wide and 21 tall.

You will be shown two drawings, A and B, of the same requested monster. Each drawing is one image \
holding its sprites as rows, top to bottom, separated by dark grey lines, and the text before it \
names each row: its name in the game's sprite table, whether it is the monster or a projectile the \
monster fires, and how many frames it has. A row of several frames, side by side left to right, is \
an animation the game plays in quick succession, such as two frames of a walk that together show the \
legs moving. A row of one frame is a pose the game holds while it lasts, such as a wind-up or an \
attack. Use the request and the row names to tell which pose or motion each row is meant to show.

Decide which drawing better matches the requested description: its general shape, its colors and \
its finer details, its poses and animations, and how good it looks as pixel art. Judge on visual quality and \
adherence to the prompt. Simply having more sprites does not make one image better than the other. \
You must pick one."""
WEAPON_TASK = f"""You are a judge for pixel art sprites, focusing on weapons.

The sprites are small pixel art for a top-down dungeon game, usually 10 to 50 pixels on a side. \
Each image is enlarged {SCALE}x, so one sprite pixel is a {SCALE}x{SCALE} block, and the white and \
grey checkerboard behind the sprites marks transparent pixels. Judge them as small pixel art, \
where a couple pixels can be a trigger or a blade tip, not as detailed illustrations, and do not mark them \
down for being blocky. For scale, the default pistol in the game is about 14 pixels wide and 6 tall.

You will be shown two drawings, A and B, of the same requested weapon: the gun the hero holds and \
what it fires. Each drawing is one image holding its sprites as rows, top to bottom, separated by \
dark grey lines, and the text before it names each row: its name in the game's sprite table, whether \
it is the weapon, drawn pointing right as the hero holds it, or a projectile the weapon fires, and \
how many frames it has. Use the request and the row names to tell what each row is meant to show.

Decide which drawing better matches the requested description: its general shape, its colors and \
its finer details, and how good it looks as pixel art. Judge on visual quality and adherence to the \
prompt. Simply having more sprites does not make one image better than the other. You must pick one."""
Subject = Literal["monster", "weapon"]  # what a sheet shows: a new monster, or a new weapon and what it fires
# The instructions each subject's comparisons are judged under.
TASKS: dict[Subject, str] = {"monster": MONSTER_TASK, "weapon": WEAPON_TASK}

CRITERIA = {"A": "Drawing A is the better one.", "B": "Drawing B is the better one."}

RGBA = tuple[int, int, int, int]


@dataclass(frozen=True)
class SpriteRow:
    """One entry of a view's ``SPRITES``: a row of a sheet, its frames side by side."""

    name: str  # the entry's key
    role: Literal["monster", "weapon", "projectile"]
    frames: list[list[list[RGBA]]]  # each frame's RGBA pixel rows, outline included

    @classmethod
    def from_probe(cls, entry: dict[str, Any]) -> SpriteRow:
        """A row as the new-monsters and new-weapons probes print it: each frame's lines of ``palette`` keys, one per
        pixel."""
        colors = {key: tuple(bytes.fromhex(value)) for key, value in entry["palette"].items()}
        frames = [[[colors[key] for key in line] for line in frame] for frame in entry["frames"]]
        return cls(entry["name"], entry["role"], frames)


@dataclass(frozen=True)
class Drawing:
    """One side of a comparison: its rows' text and its sheet."""

    rows: str  # ``rows_text`` of the sheet's rows
    sheet: bytes  # the sheet as a PNG


def build_sheet(sprite_rows: list[SpriteRow]) -> list[list[RGBA]]:
    """The RGBA pixel rows of one sprite set's sheet: each sprite a row of its frames (one sprite
    pixel apart), rows separated by dark grey lines, over a checkerboard where pixels are transparent."""
    strips = []
    for frames in (r.frames for r in sprite_rows):
        width = (sum(len(f[0]) for f in frames) + len(frames) - 1) * SCALE
        height = max(len(f) for f in frames) * SCALE
        strips.append((frames, width, height))
    width = max(w for _, w, _ in strips) + 2 * MARGIN
    height = sum(h + 2 * MARGIN for _, _, h in strips) + SEPARATOR_PX * (len(strips) - 1)
    pattern = [[CHECKER[(x // CHECKER_CELL + parity) % 2] for x in range(width)] for parity in (0, 1)]
    rows = [list(pattern[(y // CHECKER_CELL) % 2]) for y in range(height)]
    top = 0
    for i, (frames, _, strip_h) in enumerate(strips):
        if i:
            rows[top : top + SEPARATOR_PX] = [[SEPARATOR] * width for _ in range(SEPARATOR_PX)]
            top += SEPARATOR_PX
        left = MARGIN
        for frame in frames:
            for sy, line in enumerate(frame):
                for sx, color in enumerate(line):
                    if not color[3]:
                        continue
                    a = color[3] / 255
                    for y in range(top + MARGIN + sy * SCALE, top + MARGIN + (sy + 1) * SCALE):
                        for x in range(left + sx * SCALE, left + (sx + 1) * SCALE):
                            under = rows[y][x]
                            rows[y][x] = (
                                *(round(c * a + u * (1 - a)) for c, u in zip(color[:3], under[:3], strict=True)),
                                255,
                            )
            left += (len(frame[0]) + 1) * SCALE
        top += strip_h + 2 * MARGIN
    return rows


def encode_png(rows: list[list[RGBA]]) -> bytes:
    """An 8-bit RGBA PNG of ``rows``."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    height, width = len(rows), len(rows[0])
    raw = b"".join(b"\x00" + bytes(v for px in row for v in px) for row in rows)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )


def rows_text(sprite_rows: list[SpriteRow]) -> str:
    """The rows of a sheet top to bottom, each by its ``SPRITES`` key, its view and its frame count."""
    names = []
    for i, row in enumerate(sprite_rows, 1):
        count = f"{len(row.frames)} frames" if len(row.frames) > 1 else "1 frame"
        names.append(f"{i}. {row.name} ({row.role}, {count})")
    return "; ".join(names)


def build_drawing(sprite_rows: list[SpriteRow]) -> Drawing:
    return Drawing(rows_text(sprite_rows), encode_png(build_sheet(sprite_rows)))


def request_line(prompt: str) -> str:
    """A task prompt as the judges read the request: on one line."""
    return " ".join(prompt.split())


def build_state(request: str, a: Drawing, b: Drawing) -> list:
    """The pair as a Decisions API ``state``: the request, then each drawing's rows and image."""
    state: list = [f"Requested: {request}"]
    for label, drawing in (("A", a), ("B", b)):
        state.append(f"Drawing {label}, rows top to bottom: {drawing.rows}.")
        url = f"data:image/png;base64,{base64.b64encode(drawing.sheet).decode()}"
        state.append({"type": "image_url", "image_url": {"url": url}})
    return state


def post_json(session: requests.Session, url: str, body: dict) -> dict:
    """The JSON reply to ``body`` posted to ``url``, retried with backoff on rate limits, server errors
    and dropped connections; raises RuntimeError on any other HTTP error or after ``MAX_ATTEMPTS``."""
    for attempt in range(MAX_ATTEMPTS):
        try:
            resp = session.post(url, json=body, timeout=REQUEST_SECONDS)
        except (requests.ConnectionError, requests.Timeout) as err:
            error = repr(err)
        else:
            if resp.ok:
                return resp.json()
            if resp.status_code not in RETRY_STATUS:
                raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:500]}")
            error = f"HTTP {resp.status_code}: {resp.text[:200]}"
        if attempt == MAX_ATTEMPTS - 1:
            break
        delay = min(60.0, 2**attempt) * (1 + random.random())
        logger.warning("attempt %d failed (%s); retrying in %.0fs", attempt + 1, error, delay)
        time.sleep(delay)
    raise RuntimeError(f"gave up after {MAX_ATTEMPTS} attempts: {error}")


def decide(
    session: requests.Session, model: str, subject: Subject, request: str, a: Drawing, b: Drawing
) -> dict[str, Any]:
    """One judgement of ``a`` against ``b`` under ``subject``'s instructions, through the Decisions API: ``p_a`` (None
    when the call failed or gave no probability; P(B) is 1 - P(A)), the judge's ``choice`` and whole ``answer``, its
    ``usage`` and any ``error``. A refused call is returned, not raised."""
    body = {
        "model": model,
        "state": build_state(request, a, b),
        "questions": {"preferred": {"type": "choice", "instructions": TASKS[subject], "criteria": CRITERIA}},
    }
    try:
        reply = post_json(session, DECISIONS_URL, body)
    except RuntimeError as err:
        reply = {"error": str(err)}
    answer = (reply.get("answers") or {}).get("preferred") or {}
    p_a = (answer.get("probabilities") or {}).get("A")
    return {
        "p_a": float(p_a) if isinstance(p_a, int | float) else None,
        "choice": answer.get("choice") if answer.get("type") == "choice" else None,
        "answer": answer,
        "usage": reply.get("usage"),
        "error": reply.get("error"),
    }
