import math

import pytest

from dungeon.geometry import (
    AABB,
    Vec2,
    aabb_mtv,
    aabb_overlap,
    axis_pushes,
    circle_vs_aabb,
    segment_vs_aabb,
    segment_vs_circle,
    swept_circle_vs_aabb,
)


def test_vec2_basics() -> None:
    a = Vec2(3, 4)
    assert a.length() == 5
    assert a.normalized().length() == pytest.approx(1)
    assert Vec2(0, 0).normalized() == Vec2(0, 0)
    assert (a + Vec2(1, 1)) == Vec2(4, 5)
    assert (a - Vec2(1, 1)) == Vec2(2, 3)
    assert a * 2 == Vec2(6, 8)
    assert a.dot(Vec2(1, 0)) == 3
    r = Vec2(1, 0).rotated(math.pi / 2)
    assert r.x == pytest.approx(0, abs=1e-12) and r.y == pytest.approx(1)
    assert Vec2(10, 0).clamped(3) == Vec2(3, 0)


def test_aabb_overlap_and_touching() -> None:
    a = AABB(0, 0, 10, 10)
    assert aabb_overlap(a, AABB(5, 5, 15, 15))
    assert not aabb_overlap(a, AABB(10, 0, 20, 10))  # touching edge
    assert not aabb_overlap(a, AABB(11, 0, 20, 10))


def test_mtv_picks_shallowest_axis() -> None:
    a = AABB(0, 0, 10, 10)
    b = AABB(8, -5, 30, 15)  # overlaps a by 2 in x
    assert aabb_mtv(a, b) == Vec2(-2, 0)
    c = AABB(-5, 9, 15, 30)  # overlaps a by 1 in y
    assert aabb_mtv(a, c) == Vec2(0, -1)
    assert aabb_mtv(a, AABB(20, 20, 30, 30)) == Vec2(0, 0)
    moved = a.moved(*aabb_mtv(a, b))
    assert not aabb_overlap(moved, b)


def test_axis_pushes_sorted_and_separating() -> None:
    a = AABB(0, 0, 10, 10)
    b = AABB(7, 2, 20, 8)
    pushes = axis_pushes(a, b)
    mags = [abs(p.x) + abs(p.y) for p in pushes]
    assert mags == sorted(mags)
    for p in pushes:
        assert not aabb_overlap(a.moved(p.x, p.y), b)


def test_segment_vs_aabb() -> None:
    box = AABB(10, -1, 12, 1)
    assert segment_vs_aabb(Vec2(0, 0), Vec2(20, 0), box) == pytest.approx(0.5)
    assert segment_vs_aabb(Vec2(0, 5), Vec2(20, 5), box) is None
    assert segment_vs_aabb(Vec2(0, 0), Vec2(5, 0), box) is None  # stops short
    assert segment_vs_aabb(Vec2(11, 0), Vec2(30, 0), box) == 0.0  # starts inside
    # vertical segment (zero x delta) inside the x slab
    assert segment_vs_aabb(Vec2(11, -10), Vec2(11, 10), box) == pytest.approx(0.45)


def test_segment_vs_circle() -> None:
    assert segment_vs_circle(Vec2(0, 0), Vec2(10, 0), Vec2(5, 0), 1) == pytest.approx(0.4)
    assert segment_vs_circle(Vec2(0, 5), Vec2(10, 5), Vec2(5, 0), 1) is None
    assert segment_vs_circle(Vec2(5, 0), Vec2(10, 0), Vec2(5, 0), 1) == 0.0


def test_swept_circle_cannot_tunnel_thin_box() -> None:
    thin = AABB(100, -50, 100.5, 50)
    # one huge step jumps straight over the box
    t = swept_circle_vs_aabb(Vec2(0, 0), Vec2(1000, 0), 2, thin)
    assert t is not None
    assert 0.0 < t < 0.1


def test_circle_vs_aabb() -> None:
    box = AABB(0, 0, 10, 10)
    assert circle_vs_aabb(Vec2(12, 5), 3, box)
    assert not circle_vs_aabb(Vec2(13, 13), 3, box)
