from dungeon.geometry import Vec2
from dungeon.input import InputState
from dungeon.sim.events import GameOver, Victory
from dungeon.sim.state import Phase
from helpers import DEFAULT_CONFIG, add_monster, count, empty_state, state_hash_of

CFG = DEFAULT_CONFIG
IDLE = InputState(aim=Vec2(160, 0))


def test_victory_on_last_kill_and_frozen_after() -> None:
    world, state = empty_state(hero_pos=Vec2(160, 280))
    state.monsters = []
    wolf = add_monster(state, CFG, "wolf", Vec2(160, 200))
    wolf.attack_cooldown = 1e9
    wolf.hp = 1
    events = []
    for _ in range(60):
        events += world.step(state, InputState(aim=wolf.pos, fire=True))
        if state.phase is not Phase.PLAYING:
            break
    assert state.phase is Phase.VICTORY
    assert count(events, Victory) == 1
    before = state_hash_of(state)
    assert world.step(state, InputState(aim=Vec2(0, 0), fire=True, move=Vec2(1, 0))) == []
    assert state_hash_of(state) == before


def test_game_over_at_zero_hp_and_frozen_after() -> None:
    world, state = empty_state(hero_pos=Vec2(160, 200))
    wolf = add_monster(state, CFG, "wolf", Vec2(140, 200))
    state.hero.hp = 1
    events = []
    for _ in range(120):
        events += world.step(state, IDLE)
        if state.phase is not Phase.PLAYING:
            break
    assert state.phase is Phase.GAME_OVER
    assert state.hero.hp == 0
    assert count(events, GameOver) == 1
    before = state_hash_of(state)
    assert world.step(state, IDLE) == []
    assert state_hash_of(state) == before
    assert wolf.hp == CFG.monster("wolf").hp
