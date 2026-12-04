import pytest

from dungeon.config import DEFAULT_CONFIG
from dungeon.env import GAME_OVER, TIMEOUT, VICTORY, DungeonEnv
from dungeon.evaluation import EpisodeResult, apply_overrides, run_episode, summarize
from dungeon.input import InputState


def test_overrides() -> None:
    cfg = apply_overrides(
        DEFAULT_CONFIG, ["hero.hp=3", "wolf.speed=110.5", "troll.attack.draw_time=0.5"]
    )
    assert cfg.hero.hp == 3
    assert cfg.monster("wolf").speed == 110.5
    assert cfg.monster("troll").attack.draw_time == 0.5  # type: ignore[union-attr]
    assert DEFAULT_CONFIG.hero.hp == 6  # the default is untouched
    with pytest.raises(ValueError):
        apply_overrides(DEFAULT_CONFIG, ["hero.nope=1"])
    with pytest.raises(ValueError):
        apply_overrides(DEFAULT_CONFIG, ["hero.hp"])


def test_env_times_out() -> None:
    env = DungeonEnv(max_steps=30)
    env.reset(0)
    results = [env.step(InputState()) for _ in range(30)]
    assert not any(r.done for r in results[:-1])
    assert results[-1].done and results[-1].outcome == TIMEOUT


def test_env_requires_reset() -> None:
    with pytest.raises(RuntimeError):
        DungeonEnv().step(InputState())


def test_summary_metrics() -> None:
    results = [
        EpisodeResult("b", 0, VICTORY, 10.0, 1, 10, 5, {"wolf": 1, "troll": 0}),
        EpisodeResult("b", 1, VICTORY, 20.0, 0, 30, 15, {"wolf": 0, "troll": 0}),
        EpisodeResult("b", 2, GAME_OVER, 5.0, 6, 20, 0, {"wolf": 2, "troll": 4}),
        EpisodeResult("b", 3, TIMEOUT, 180.0, 2, 0, 0, {"wolf": 0, "troll": 2}),
    ]
    s = summarize(results)
    assert s["win_rate"] == 0.5
    assert s["loss_rate"] == 0.25
    assert s["timeout_rate"] == 0.25
    assert s["mean_clear_time"] == 15.0
    assert s["median_clear_time"] == 15.0
    assert s["mean_damage_taken"] == 2.25
    assert s["accuracy"] == round(20 / 60, 4)
    assert s["mean_damage_to_hero_by_monster"] == {"troll": 1.5, "wolf": 0.75}


def test_run_episode_counts_damage_consistently() -> None:
    r = run_episode("random", 3)
    assert r.damage_taken == sum(r.damage_by_kind.values())
    assert 0 <= r.shots_hit <= r.shots_fired
