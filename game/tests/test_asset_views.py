"""Every kind the game uses has a view, and each view's frame() names a real sprite. No pygame."""

import pytest

from dungeon.bots.skilled_bot import SkilledBot
from dungeon.config import DEFAULT_CONFIG
from dungeon.geometry import Vec2
from dungeon.render.assets.base import DrawContext
from dungeon.render.assets.hero import HeroView
from dungeon.render.assets.registry import MONSTER_VIEWS, PROJECTILE_VIEWS, WEAPON_VIEWS
from dungeon.sim.state import AttackPhase, Monster, Phase
from dungeon.sim.world import World

CFG = DEFAULT_CONFIG


def test_every_configured_kind_has_a_view() -> None:
    for m in CFG.monsters:
        assert m.kind in MONSTER_VIEWS, f"monster {m.kind!r} has no view in registry.py"
    assert CFG.gun.kind in WEAPON_VIEWS, f"gun {CFG.gun.kind!r} has no view in registry.py"
    assert CFG.gun.projectile in PROJECTILE_VIEWS, f"{CFG.gun.projectile!r} has no view"


def test_every_projectile_fired_in_play_has_a_view() -> None:
    world = World(CFG)
    state = world.reset(1)
    bot = SkilledBot(CFG, 1)
    seen: set[str] = set()
    for _ in range(round(20.0 / CFG.sim.dt)):
        world.step(state, bot.act(state))
        seen.update(p.kind for p in state.projectiles)
        if state.phase is not Phase.PLAYING:
            break
    missing = seen - set(PROJECTILE_VIEWS)
    assert not missing, f"projectiles with no view in registry.py: {sorted(missing)}"


@pytest.mark.parametrize(
    ("views", "attrs"),
    [
        (MONSTER_VIEWS, ("SPRITES", "ANCHOR", "POOF_COLOR")),
        (PROJECTILE_VIEWS, ("SPRITES", "PUFF_COLOR")),
        (WEAPON_VIEWS, ("SPRITES", "GRIP")),
    ],
)
def test_views_declare_their_class_attributes(views, attrs) -> None:
    for kind, view in views.items():
        for attr in attrs:
            assert hasattr(view, attr), f"{view.__name__} ({kind!r}) does not set {attr}"
        assert view.SPRITES, f"{view.__name__} has no sprites"


def _cases():
    for phase in AttackPhase:
        for vel in (Vec2(0, 0), Vec2(60, 0)):
            for timer in (0.0, 0.05, 10.0):
                for anim_time in (0.0, 0.37, 1.9):
                    yield phase, vel, timer, anim_time


@pytest.mark.parametrize("kind", sorted(MONSTER_VIEWS))
def test_monster_frames_name_real_sprites(kind: str) -> None:
    view = MONSTER_VIEWS[kind]({})  # frame() needs no built surfaces
    state = World(CFG).reset(0)
    for phase, vel, timer, anim_time in _cases():
        m = Monster(id=3, kind=kind, pos=Vec2(160, 160), hp=1, vel=vel)
        m.attack_phase, m.attack_timer = phase, timer
        name, index = view.frame(m, DrawContext(CFG, state, anim_time, ()))
        assert name in view.SPRITES, f"{kind} {phase}: frame() names unknown sprite {name!r}"
        assert 0 <= index < len(view.SPRITES[name].frames), f"{kind} {phase}: {name}[{index}]"


def test_hero_frames_name_real_sprites() -> None:
    view = HeroView({}, WEAPON_VIEWS[CFG.gun.kind]({}))
    state = World(CFG).reset(0)
    for rolling in (False, True):
        for vel in (Vec2(0, 0), Vec2(60, 0)):
            for anim_time in (0.0, 0.37, 1.9):
                state.hero.vel = vel
                state.hero.roll.timer = 0.1 if rolling else 0.0
                state.hero.roll.elapsed = 0.07 if rolling else 0.0
                name, index = view.frame(state.hero, DrawContext(CFG, state, anim_time, ()))
                assert name in view.SPRITES and 0 <= index < len(view.SPRITES[name].frames)
