from dungeon.geometry import Vec2
from dungeon.input import InputState
from dungeon.sim.events import ReloadFinished, ReloadStarted, ShotFired
from helpers import DEFAULT_CONFIG, DT, count, empty_state, run

CFG = DEFAULT_CONFIG
FIRE = InputState(aim=Vec2(160, 200), fire=True)
IDLE = InputState(aim=Vec2(160, 200))
RELOAD = InputState(aim=Vec2(160, 200), reload_pressed=True)


def steps(seconds: float) -> int:
    return round(seconds / DT)


def test_cooldown_enforced_while_held() -> None:
    world, state = empty_state()
    events = run(world, state, FIRE, steps(2.5 * CFG.gun.fire_cooldown))
    # shots at t = 0, 1 and 2 cooldowns
    assert count(events, ShotFired) == min(3, CFG.gun.magazine)


def test_magazine_empties_after_six_and_auto_reloads() -> None:
    world, state = empty_state()
    events = run(world, state, FIRE, steps(CFG.gun.magazine * CFG.gun.fire_cooldown) + 1)
    assert count(events, ShotFired) == CFG.gun.magazine
    assert state.hero.gun.ammo == 0
    assert count(events, ReloadStarted) == 1  # 7th trigger pull started the reload
    assert state.hero.gun.reloading


def test_reload_takes_configured_time() -> None:
    world, state = empty_state()
    state.hero.gun.ammo = CFG.gun.magazine - 1
    run(world, state, RELOAD, 1)
    n = steps(CFG.gun.reload_time)
    events = run(world, state, IDLE, n - 1)
    assert count(events, ReloadFinished) == 0
    events = run(world, state, IDLE, 1)
    assert count(events, ReloadFinished) == 1
    assert state.hero.gun.ammo == CFG.gun.magazine


def test_no_firing_during_reload() -> None:
    world, state = empty_state()
    state.hero.gun.ammo = CFG.gun.magazine - 1
    run(world, state, RELOAD, 1)
    events = run(world, state, FIRE, steps(CFG.gun.reload_time) - 2)
    assert count(events, ShotFired) == 0
    assert state.hero.gun.ammo == CFG.gun.magazine - 1


def test_reload_ignored_when_full() -> None:
    world, state = empty_state()
    events = run(world, state, RELOAD, 1)
    assert count(events, ReloadStarted) == 0
    assert not state.hero.gun.reloading


def test_reload_continues_during_roll() -> None:
    world, state = empty_state()
    state.hero.gun.ammo = 0
    run(world, state, RELOAD, 1)
    timer = state.hero.gun.reload_timer
    run(world, state, InputState(move=Vec2(1, 0), aim=Vec2(160, 200), roll_pressed=True), 1)
    assert state.hero.roll.active
    assert state.hero.gun.reload_timer < timer
    events = run(world, state, IDLE, steps(CFG.gun.reload_time))
    assert count(events, ReloadFinished) == 1
