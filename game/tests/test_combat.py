from dungeon.geometry import Vec2
from dungeon.input import InputState
from dungeon.sim.combat import damage_hero, damage_monster, hero_hurtbox, melee_hit
from dungeon.sim.events import Event, HeroHurt, MonsterHurt
from dungeon.sim.state import AttackInstance, GameState, Projectile, Team
from helpers import DEFAULT_CONFIG, DT, add_monster, count, empty_state, frozen_monsters_config, run

CFG = DEFAULT_CONFIG


def _arrow(state: GameState, source_id: int, pos: Vec2, vel: Vec2) -> Projectile:
    p = Projectile(
        id=state.new_id(),
        kind="arrow",
        team=Team.MONSTER,
        pos=pos,
        vel=vel,
        radius=2,
        damage=1,
        lifetime=3,
        origin=pos,
        source_id=source_id,
        source_kind="troll",
    )
    state.projectiles.append(p)
    return p


def test_one_hit_per_attack_instance() -> None:
    _world, state = empty_state(hero_pos=Vec2(160, 200))
    wolf = add_monster(state, CFG, "wolf", Vec2(140, 200))
    attack = AttackInstance(id=state.new_id())
    hitbox = hero_hurtbox(state.hero, CFG)
    events: list[Event] = []
    assert melee_hit(state, wolf, attack, hitbox, 1, CFG, events)
    state.hero.hurt_timer = 0.0  # even without i-frames, the same instance can't hit again
    assert not melee_hit(state, wolf, attack, hitbox, 1, CFG, events)
    assert count(events, HeroHurt) == 1


def test_post_hit_iframes() -> None:
    world, state = empty_state(hero_pos=Vec2(160, 200))
    wolf = add_monster(state, CFG, "wolf", Vec2(100, 100))
    events: list[Event] = []
    assert damage_hero(state, 1, wolf, CFG, events)
    n = round(CFG.hero.hurt_iframes / DT)
    for _ in range(n - 1):
        world.step(state, InputState(aim=Vec2(0, 0)))
        assert not damage_hero(state, 1, wolf, CFG, events)
    world.step(state, InputState(aim=Vec2(0, 0)))
    assert damage_hero(state, 1, wolf, CFG, events)
    assert state.hero.hp == CFG.hero.hp - 2


def test_no_friendly_fire() -> None:
    cfg = frozen_monsters_config()
    world, state = empty_state(cfg, hero_pos=Vec2(160, 280))
    troll = add_monster(state, cfg, "troll", Vec2(60, 100))
    wolf = add_monster(state, cfg, "wolf", Vec2(120, 100))
    wolf.attack_cooldown = 1e9
    troll.attack_cooldown = 1e9
    # a monster arrow flying straight through the wolf
    _arrow(state, troll.id, Vec2(100, 95), Vec2(220, 0))
    events = run(world, state, InputState(aim=Vec2(0, 0)), 30)
    assert count(events, MonsterHurt) == 0
    assert wolf.hp == cfg.monster("wolf").hp


def test_hero_bullet_does_not_hit_hero() -> None:
    world, state = empty_state(hero_pos=Vec2(160, 200))
    events = run(world, state, InputState(aim=Vec2(160, 199), fire=True), 30)
    assert count(events, HeroHurt) == 0


def test_hp_never_below_zero() -> None:
    _world, state = empty_state(hero_pos=Vec2(160, 200))
    wolf = add_monster(state, CFG, "wolf", Vec2(100, 100))
    state.hero.hp = 1
    events: list[Event] = []
    assert damage_hero(state, 5, wolf, CFG, events)
    assert state.hero.hp == 0
    damage_monster(wolf, 99, Vec2(1, 0), CFG, events)
    assert wolf.hp == 0
