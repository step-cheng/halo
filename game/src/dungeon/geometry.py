"""2D geometry primitives: vectors, axis-aligned boxes, and swept tests.

Pure Python, no third-party dependencies. All values are logical pixels.
"""

from __future__ import annotations

import math
from collections.abc import Iterator
from dataclasses import dataclass


class Vec2:
    """An immutable 2D vector.

    A slotted plain class rather than a frozen dataclass: it is created in hot loops,
    and a frozen dataclass constructor is several times slower. Treat it as immutable.
    """

    __slots__ = ("x", "y")

    def __init__(self, x: float, y: float) -> None:
        self.x = float(x)
        self.y = float(y)

    def __add__(self, other: Vec2) -> Vec2:
        return Vec2(self.x + other.x, self.y + other.y)

    def __sub__(self, other: Vec2) -> Vec2:
        return Vec2(self.x - other.x, self.y - other.y)

    def __mul__(self, k: float) -> Vec2:
        return Vec2(self.x * k, self.y * k)

    __rmul__ = __mul__

    def __neg__(self) -> Vec2:
        return Vec2(-self.x, -self.y)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Vec2) and self.x == other.x and self.y == other.y

    def __hash__(self) -> int:
        return hash((self.x, self.y))

    def __repr__(self) -> str:
        return f"Vec2({self.x!r}, {self.y!r})"

    def __iter__(self) -> Iterator[float]:
        yield self.x
        yield self.y

    def dot(self, other: Vec2) -> float:
        """Dot product."""
        return self.x * other.x + self.y * other.y

    def cross(self, other: Vec2) -> float:
        """Z component of the 3D cross product."""
        return self.x * other.y - self.y * other.x

    def length(self) -> float:
        """Euclidean length."""
        return math.hypot(self.x, self.y)

    def length_sq(self) -> float:
        """Squared length."""
        return self.x * self.x + self.y * self.y

    def normalized(self) -> Vec2:
        """Unit vector in the same direction, or the zero vector if this is (near) zero."""
        n = math.hypot(self.x, self.y)
        if n < 1e-12:
            return ZERO
        return Vec2(self.x / n, self.y / n)

    def perp(self) -> Vec2:
        """This vector rotated +90 degrees (clockwise on screen, since +y is down)."""
        return Vec2(-self.y, self.x)

    def rotated(self, radians: float) -> Vec2:
        """This vector rotated by ``radians``."""
        c, s = math.cos(radians), math.sin(radians)
        return Vec2(self.x * c - self.y * s, self.x * s + self.y * c)

    def distance_to(self, other: Vec2) -> float:
        """Distance between two points."""
        return math.hypot(self.x - other.x, self.y - other.y)

    def clamped(self, max_length: float) -> Vec2:
        """This vector, shortened to ``max_length`` if it is longer."""
        n = math.hypot(self.x, self.y)
        if n <= max_length or n < 1e-12:
            return self
        k = max_length / n
        return Vec2(self.x * k, self.y * k)

    def is_finite(self) -> bool:
        """True if both components are finite numbers."""
        return math.isfinite(self.x) and math.isfinite(self.y)

    @staticmethod
    def from_angle(radians: float) -> Vec2:
        """Unit vector at ``radians`` from +x."""
        return Vec2(math.cos(radians), math.sin(radians))


ZERO = Vec2(0.0, 0.0)


@dataclass(frozen=True, slots=True)
class AABB:
    """Axis-aligned box given by its min and max corners."""

    x0: float
    y0: float
    x1: float
    y1: float

    @staticmethod
    def from_center(cx: float, cy: float, w: float, h: float) -> AABB:
        """Build a box from its centre and size."""
        return AABB(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)

    @property
    def w(self) -> float:
        return self.x1 - self.x0

    @property
    def h(self) -> float:
        return self.y1 - self.y0

    @property
    def center(self) -> Vec2:
        return Vec2((self.x0 + self.x1) / 2, (self.y0 + self.y1) / 2)

    def moved(self, dx: float, dy: float) -> AABB:
        """This box translated by (dx, dy)."""
        return AABB(self.x0 + dx, self.y0 + dy, self.x1 + dx, self.y1 + dy)

    def expanded(self, r: float) -> AABB:
        """This box grown by ``r`` on every side."""
        return AABB(self.x0 - r, self.y0 - r, self.x1 + r, self.y1 + r)

    def contains_point(self, p: Vec2) -> bool:
        """True if ``p`` lies inside or on the edge."""
        return self.x0 <= p.x <= self.x1 and self.y0 <= p.y <= self.y1

    def contains_box(self, other: AABB, eps: float = 0.0) -> bool:
        """True if ``other`` lies inside this box, allowing ``eps`` slack."""
        return (
            other.x0 >= self.x0 - eps
            and other.y0 >= self.y0 - eps
            and other.x1 <= self.x1 + eps
            and other.y1 <= self.y1 + eps
        )


def overlap_depth(a: AABB, b: AABB) -> float:
    """Smallest penetration depth between two boxes (<= 0 when they don't overlap)."""
    ox = min(a.x1, b.x1) - max(a.x0, b.x0)
    oy = min(a.y1, b.y1) - max(a.y0, b.y0)
    return min(ox, oy)


def aabb_overlap(a: AABB, b: AABB) -> bool:
    """True if the boxes overlap with positive area (touching edges don't count)."""
    return a.x0 < b.x1 and b.x0 < a.x1 and a.y0 < b.y1 and b.y0 < a.y1


def aabb_mtv(a: AABB, b: AABB) -> Vec2:
    """Minimum translation vector that moves ``a`` out of ``b``.

    Returns the zero vector if they don't overlap. Ties prefer the x axis.
    """
    if not aabb_overlap(a, b):
        return ZERO
    push_left = b.x0 - a.x1  # negative: move a left
    push_right = b.x1 - a.x0  # positive: move a right
    push_up = b.y0 - a.y1
    push_down = b.y1 - a.y0
    dx = push_left if -push_left < push_right else push_right
    dy = push_up if -push_up < push_down else push_down
    if abs(dx) <= abs(dy):
        return Vec2(dx, 0.0)
    return Vec2(0.0, dy)


def axis_pushes(a: AABB, b: AABB) -> list[Vec2]:
    """The four axis-aligned translations that move ``a`` out of ``b``, shortest first.

    Ties keep the fixed order left, right, up, down so results are deterministic.
    """
    pushes = [
        Vec2(b.x0 - a.x1, 0.0),
        Vec2(b.x1 - a.x0, 0.0),
        Vec2(0.0, b.y0 - a.y1),
        Vec2(0.0, b.y1 - a.y0),
    ]
    return sorted(pushes, key=lambda v: abs(v.x) + abs(v.y))


def segment_vs_aabb(p0: Vec2, p1: Vec2, box: AABB) -> float | None:
    """Earliest parameter t in [0, 1] where segment p0->p1 touches ``box``.

    Returns 0.0 if ``p0`` starts inside the box and None if there is no contact.
    Uses the slab method.
    """
    t_min = 0.0
    t_max = 1.0
    slabs = ((p0.x, p1.x - p0.x, box.x0, box.x1), (p0.y, p1.y - p0.y, box.y0, box.y1))
    for start, delta, lo, hi in slabs:
        if abs(delta) < 1e-12:
            if start < lo or start > hi:
                return None
            continue
        inv = 1.0 / delta
        t0 = (lo - start) * inv
        t1 = (hi - start) * inv
        if t0 > t1:
            t0, t1 = t1, t0
        t_min = max(t_min, t0)
        t_max = min(t_max, t1)
        if t_min > t_max:
            return None
    return t_min


def segment_vs_circle(p0: Vec2, p1: Vec2, center: Vec2, radius: float) -> float | None:
    """Earliest parameter t in [0, 1] where segment p0->p1 touches the circle.

    Returns 0.0 if ``p0`` starts inside the circle and None if there is no contact.
    """
    d = p1 - p0
    f = p0 - center
    c = f.length_sq() - radius * radius
    if c <= 0.0:
        return 0.0
    a = d.length_sq()
    if a < 1e-12:
        return None
    b = 2.0 * f.dot(d)
    disc = b * b - 4.0 * a * c
    if disc < 0.0:
        return None
    t = (-b - math.sqrt(disc)) / (2.0 * a)
    if 0.0 <= t <= 1.0:
        return t
    return None


def swept_circle_vs_aabb(p0: Vec2, p1: Vec2, radius: float, box: AABB) -> float | None:
    """Earliest t where a circle of ``radius`` moving p0->p1 touches ``box``.

    The box is grown by the radius (a slightly conservative Minkowski sum at the
    corners), which can never let a fast circle tunnel through a thin box.
    """
    return segment_vs_aabb(p0, p1, box.expanded(radius))


def circle_vs_aabb(center: Vec2, radius: float, box: AABB) -> bool:
    """True if the circle and box overlap."""
    cx = min(max(center.x, box.x0), box.x1)
    cy = min(max(center.y, box.y0), box.y1)
    dx = center.x - cx
    dy = center.y - cy
    return dx * dx + dy * dy < radius * radius
