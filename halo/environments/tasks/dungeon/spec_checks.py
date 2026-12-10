"""Pieces the hand-written spec families (new monsters, new weapons) share: reading a measurement, turning a spec's
word, range or number into the range a measurement must fall in, the shape of a volley, and whether a projectile's
hitbox fits its sprite. Each family keeps its own scales: the same word means different numbers in each."""

from __future__ import annotations

import math
from typing import Any

INF = math.inf
SPREADS = ("aimed", "fan", "ring")


def dig(d: Any, *keys: Any) -> Any:
    """``d[k0][k1]...``, or None when a level is missing or holds an error."""
    for k in keys:
        if not isinstance(d, dict) or "error" in d or k not in d:
            return None
        d = d[k]
    return d


def band_range(
    bands: dict[str, tuple[float, float]], want: Any, slack: tuple[float, float], name: str
) -> tuple[float, float]:
    """``want`` (a word of ``bands``, ``[lo, hi]`` or a number) as an inclusive range, widened by ``slack``
    (absolute, relative)."""
    if isinstance(want, str):
        if want not in bands:
            raise ValueError(f"{name!r} has no band {want!r}; it has {sorted(bands)}")
        lo, hi = bands[want]
    elif isinstance(want, list | tuple):
        lo, hi = want
    else:
        lo = hi = float(want)
    abs_, rel = slack
    return lo - abs_ - rel * abs(lo), hi + abs_ + (rel * abs(hi) if rel else 0.0)  # 0 * inf would be nan


def within(got: Any, lo: float, hi: float) -> bool | None:
    """Every measured value in [lo, hi]; None when nothing was measured."""
    if got is None:
        return None
    values = got if isinstance(got, list) else [got]
    return bool(values) and all(isinstance(v, int | float) and lo <= v <= hi for v in values)


def spread_shape(offsets: list[float], slack: float) -> tuple[str | None, list[float]]:
    """aimed (every projectile along the aim), fan (spread evenly around the aim), ring (evenly all around) or
    uneven, and the angles between neighbouring projectiles; ``offsets`` are each projectile's flight angle to the
    aim, in degrees, of one volley."""
    offsets = sorted(offsets)
    if not offsets:
        return None, []
    gaps = [b - a for a, b in zip(offsets, offsets[1:], strict=False)]
    if offsets[-1] - offsets[0] <= slack:
        return "aimed", gaps
    ring_gap = 360.0 / len(offsets)
    if len(offsets) >= 3 and all(abs(g - ring_gap) <= slack for g in [*gaps, 360.0 - (offsets[-1] - offsets[0])]):
        return "ring", gaps
    even = max(gaps) - min(gaps) <= slack
    centred = abs((offsets[0] + offsets[-1]) / 2) <= slack
    return ("fan" if even and centred else "uneven"), gaps


def fits_sprite(radius: float | None, art: Any) -> bool:
    """A round hitbox of ``radius`` within 1 px of the painted sprite: between half its short and long sides."""
    if radius is None or not isinstance(art, dict) or "width" not in art:
        return False
    short, long = sorted((art["width"], art["height"]))
    return short / 2 - 1 <= radius <= long / 2 + 1
