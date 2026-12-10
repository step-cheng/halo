"""Hurtboxes match the art: the hero's sits 1 px inside its standing and walking sprites, and
each default monster's lies within 1 px of the painted edge of its body (the frames it shows
while moving). No pygame."""

import pytest

from dungeon.config import DEFAULT_CONFIG, BoxDef
from dungeon.geometry import Vec2
from dungeon.render.assets.base import DrawContext
from dungeon.render.assets.hero import HeroView
from dungeon.render.assets.registry import MONSTER_VIEWS
from dungeon.render.pixels import Grid
from dungeon.sim.state import AttackPhase, Monster
from dungeon.sim.world import World

CFG = DEFAULT_CONFIG


def painted_edges(grid: Grid, anchor: tuple[int, int], flip: bool) -> tuple[int, int, int, int]:
    """[left, top, right, bottom] of the grid's coloured pixels relative to the anchor; ``flip``
    mirrors the grid as the canvas does, about the same anchor."""
    width = len(grid[0])
    xs = [width - 1 - x if flip else x for row in grid for x, ch in enumerate(row) if ch != "."]
    ys = [y for y, row in enumerate(grid) if row.strip(".")]
    ax, ay = anchor
    return min(xs) - ax, min(ys) - ay, max(xs) + 1 - ax, max(ys) + 1 - ay


def box_edges(box: BoxDef) -> tuple[float, float, float, float]:
    return box.ox - box.w / 2, box.oy - box.h / 2, box.ox + box.w / 2, box.oy + box.h / 2


@pytest.mark.parametrize("sprite", ["hero_idle", "hero_walk"])
def test_hero_hurtbox_is_one_pixel_inside_the_sprite(sprite: str) -> None:
    hurt = box_edges(CFG.hero.hurt)
    for grid in HeroView.SPRITES[sprite].frames:
        for flip in (False, True):
            left, top, right, bottom = painted_edges(grid, HeroView.ANCHOR, flip)
            assert hurt == (left + 1, top + 1, right - 1, bottom - 1), f"{sprite} flip={flip}"


def body_frames(kind: str) -> set[tuple[str, int]]:
    """The (sprite, frame) pairs a monster's view shows while it moves or stands between attacks."""
    view = MONSTER_VIEWS[kind]({})
    state = World(CFG).reset(0)
    shown = set()
    for vel in (Vec2(0.0, 0.0), Vec2(60.0, 0.0)):
        for anim_time in (0.0, 0.05, 0.13, 0.37, 0.71, 1.9):
            m = Monster(
                id=1,
                kind=kind,
                pos=Vec2(160.0, 160.0),
                hp=1,
                vel=vel,
                attack_phase=AttackPhase.MOVE,
            )
            shown.add(view.frame(m, DrawContext(CFG, state, anim_time, ())))
    return shown


@pytest.mark.parametrize("kind", ["wolf", "troll"])
def test_default_monster_hurtbox_is_within_one_pixel_of_its_body(kind: str) -> None:
    view = MONSTER_VIEWS[kind]
    hurt = box_edges(CFG.monster(kind).hurt)
    for name, index in body_frames(kind):
        for flip in (False, True):
            painted = painted_edges(view.SPRITES[name].frames[index], view.ANCHOR, flip)
            off = [abs(h - p) for h, p in zip(hurt, painted, strict=True)]
            assert max(off) <= 1.0, (
                f"{name}[{index}] flip={flip}: hurtbox {hurt}, painted {painted}"
            )
