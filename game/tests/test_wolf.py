import pytest

from dungeon.geometry import Vec2, aabb_overlap
from dungeon.input import InputState
from dungeon.sim.ai.wolf import LUNGE, bite_hitbox
from dungeon.sim.combat import hero_hurtbox
from dungeon.sim.events import AttackTelegraphStarted, BiteLanded, HeroHurt
from dungeon.sim.state import AttackPhase, GameState, Monster
from dungeon.sim.world import World
from helpers import DEFAULT_CONFIG, DT, add_monster, count, empty_state, run

CFG = DEFAULT_CONFIG
WOLF = CFG.monster("wolf")
A = WOLF.attack


def steps(seconds: float) -> int:
    return round(seconds / DT)


def _setup() -> tuple[World, GameState, Monster]:
    """Hero at (160, 200) with a wolf 20 px to its left, inside trigger range."""
    world, state = empty_state(hero_pos=Vec2(160, 200))
    wolf = add_monster(state, CFG, "wolf", Vec2(140, 200))
    return world, state, wolf


def test_state_timings() -> None:
    world, state, wolf = _setup()
    idle = InputState(aim=Vec2(160, 0))
    events = run(world, state, idle, 1)
    assert count(events, AttackTelegraphStarted) == 1
    assert wolf.attack_phase is AttackPhase.WINDUP
    phases = [wolf.attack_phase]
    for _ in range(steps(A.windup + A.lunge_time + A.recover) + 2):
        world.step(state, idle)
        phases.append(wolf.attack_phase)
    assert phases.count(AttackPhase.WINDUP) == steps(A.windup)
    assert phases.count(LUNGE) == steps(A.lunge_time)
    assert phases.count(AttackPhase.RECOVER) == steps(A.recover)
    assert phases[-1] is AttackPhase.MOVE
    assert wolf.attack_cooldown == pytest.approx(A.cooldown, abs=DT * 2)


def test_facing_locks_for_last_part_of_windup() -> None:
    world, state, wolf = _setup()
    world.step(state, InputState(aim=Vec2(160, 0)))
    assert wolf.attack_phase is AttackPhase.WINDUP
    hero = state.hero
    facings = [wolf.facing]
    # teleport the hero around the wolf every step; facing must follow until the lock
    for i in range(steps(A.windup) - 1):
        hero.pos = Vec2(140, 200) + Vec2(20, 0).rotated(0.3 * (i + 1))
        world.step(state, InputState(aim=Vec2(160, 0)))
        facings.append(wolf.facing)
    locked = steps(A.facing_lock)
    tracking = facings[:-locked]
    assert len(set((round(f.x, 6), round(f.y, 6)) for f in tracking)) == len(tracking)
    assert all(f == facings[-locked] for f in facings[-locked:])


def test_bite_only_active_during_lunge_and_lands() -> None:
    world, state, wolf = _setup()
    idle = InputState(aim=Vec2(160, 0))
    events = []
    for _ in range(steps(A.windup + A.lunge_time + A.recover) + 1):
        events += world.step(state, idle)
        if wolf.attack_phase is LUNGE:
            assert wolf.attack is not None
        else:
            assert wolf.attack is None
    assert count(events, BiteLanded) == 1
    assert count(events, HeroHurt) == 1


def test_bite_hitbox_position() -> None:
    _world, _state, wolf = _setup()
    wolf.facing = Vec2(1, 0)
    box = bite_hitbox(wolf, A)
    mx, my = A.mouth_offset
    assert box.center == Vec2(wolf.pos.x + mx + A.bite_reach, wolf.pos.y + my)
    assert box.w == A.bite.w and box.h == A.bite.h


def test_bite_misses_hero_who_steps_away() -> None:
    world, state, wolf = _setup()
    world.step(state, InputState(aim=Vec2(160, 0)))
    # walk right for the rest of the wind-up and the lunge
    events = run(
        world, state, InputState(move=Vec2(1, 0), aim=Vec2(300, 0)), steps(A.windup + A.lunge_time)
    )
    assert count(events, HeroHurt) == 0
    assert not aabb_overlap(bite_hitbox(wolf, A), hero_hurtbox(state.hero, CFG))


# @pytest.mark.parametrize("facing", [Vec2(1, 0), Vec2(-1, 0), Vec2(0, -1), Vec2(0.6, 0.8)])
# def test_bite_arc_is_drawn_ahead_of_the_bite_along_any_facing(
#     facing: Vec2, monkeypatch: pytest.MonkeyPatch
# ) -> None:
#     monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
#     import pygame

#     from dungeon.render.assets.base import DrawContext
#     from dungeon.render.assets.wolf import WolfView
#     from dungeon.render.canvas import Canvas
#     from dungeon.render.surfaces import build_sprites

#     view = WolfView(build_sprites(WolfView.SPRITES))
#     _world, state, wolf = _setup()
#     wolf.pos, wolf.facing = Vec2(100, 100), facing
#     mx, my = A.mouth_offset
#     mouth = Vec2(wolf.pos.x + mx, wolf.pos.y + my)

#     def lit_pixels(phase: AttackPhase) -> list[Vec2]:
#         surface = pygame.Surface((200, 200), pygame.SRCALPHA)
#         wolf.attack_phase = phase
#         view.draw_extras(Canvas(surface), wolf, DrawContext(CFG, state, 0.0, ()))
#         return [Vec2(x, y) for x in range(200) for y in range(200) if surface.get_at((x, y)).a]

#     assert not lit_pixels(AttackPhase.WINDUP)
#     lit = lit_pixels(AttackPhase.ACTIVE)
#     assert lit
#     mean = Vec2(sum(p.x for p in lit) / len(lit), sum(p.y for p in lit) / len(lit)) - mouth
#     ahead = mean.x * facing.x + mean.y * facing.y
#     across = mean.x * facing.y - mean.y * facing.x
#     assert ahead > A.bite_reach, "the arc sits beyond the bite centre, in front of the jaws"
#     assert abs(across) < 2.0, "the arc is centred on the line the bite points along"

#     def spread(axis: Vec2) -> float:
#         projections = [(p.x - mouth.x) * axis.x + (p.y - mouth.y) * axis.y for p in lit]
#         return max(projections) - min(projections)

#     assert spread(Vec2(facing.y, -facing.x)) > 2 * spread(facing), "the arc spans across the bite"
