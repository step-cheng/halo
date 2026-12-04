import random

import pytest

from dungeon.config import DEFAULT_CONFIG, IntentKind
from dungeon.geometry import Vec2
from dungeon.sim.ai.behaviours import band_index, choose_intent, sample_option
from dungeon.sim.state import Monster


@pytest.mark.parametrize("kind", ["wolf", "troll"])
def test_sampled_frequencies_match_weights(kind: str) -> None:
    mcfg = DEFAULT_CONFIG.monster(kind)
    rng = random.Random(1234)
    n = 20_000
    for band in mcfg.behaviour.bands:
        counts = {o.kind: 0 for o in band.options}
        for _ in range(n):
            counts[sample_option(band, rng).kind] += 1
        total = sum(o.weight for o in band.options)
        for o in band.options:
            assert counts[o.kind] / n == pytest.approx(o.weight / total, abs=0.015)


def test_troll_bands() -> None:
    table = DEFAULT_CONFIG.monster("troll").behaviour
    names = [table.bands[band_index(table, d)].name for d in (50, 119.9, 120, 219.9, 220, 999)]
    assert names == ["close", "close", "preferred", "preferred", "far", "far"]


def test_stop_uses_its_own_duration_for_wolf() -> None:
    mcfg = DEFAULT_CONFIG.monster("wolf")
    rng = random.Random(5)
    m = Monster(id=1, kind="wolf", pos=Vec2(0, 0), hp=4)
    for _ in range(2000):
        choose_intent(m, mcfg, 0, rng)
        if m.intent.kind is IntentKind.STOP:
            assert 0.3 <= m.intent.timer <= 0.8
        else:
            assert 0.4 <= m.intent.timer <= 1.2
