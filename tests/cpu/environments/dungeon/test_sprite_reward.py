"""The sprite-art reward without a game or a network: sheets drawn from hand-built rows, a scripted judge in place of
OpenRouter, and the bank on a temporary folder. From the repo root:
``python -m pytest tests/cpu/environments/dungeon/test_sprite_reward.py``."""

from __future__ import annotations

import base64
import json
import random
import zlib
from pathlib import Path
from typing import Any

import pytest

from halo.environments.episodes.episode_keys import CONTEXT_KEY, REWARD_COMPONENTS_KEY, SOLVE_RATE_KEY
from halo.environments.episodes.messages import Trajectory
from halo.environments.rollouts.episode_loop import RolloutResult
from halo.environments.tasks.dungeon.sprite_bank import BankSheet, SpriteBank
from halo.environments.tasks.dungeon.sprite_judge import (
    CHECKER,
    MARGIN,
    SCALE,
    Drawing,
    SpriteRow,
    build_drawing,
    build_sheet,
    decide,
    encode_png,
)
from halo.environments.tasks.dungeon.sprite_reward import (
    API_KEY_VARIABLE,
    FAILED_CALLS_METRIC,
    JUDGED_METRIC,
    REWARD_COMPONENT,
    SPRITES_KEY,
    SpriteArtReward,
    SpriteRewardConfig,
    build_sprite_reward,
)

G = 8  # the recipe's num_generations
RED, CLEAR = (200, 30, 30, 255), (0, 0, 0, 0)
TASK = {
    "id": "new_monsters-imp",
    "tier": "hard",
    "split": "train",
    "prompt": "Add an  imp.\n\nLook: a small red imp.",
    "changes": [{"area": "new_monsters", "family": "new_monster", "template": "handwritten", "params": {}}],
}


def _drawing(quality: int) -> Drawing:
    """A distinct one-row sheet whose ``rows`` text carries the quality the scripted judge reads."""
    frame = [[RED] * (quality + 1)]
    return Drawing(f"q{quality}", encode_png(build_sheet([SpriteRow("imp_idle", "monster", [frame])])))


def _sheet(task_id: str, step: int, member: int, drawing: Drawing) -> BankSheet:
    return BankSheet(task_id, step, member, drawing.rows, drawing.sheet)


def _result(drawing: Drawing | None, solved: bool = True, task: dict = TASK) -> RolloutResult:
    info: dict[str, Any] = {CONTEXT_KEY: {"task": json.dumps(task)}, REWARD_COMPONENTS_KEY: {"reward/objective": 1.0}}
    if drawing is not None:
        info[SPRITES_KEY] = {"rows": drawing.rows, "sheet": base64.b64encode(drawing.sheet).decode()}
    metrics = {SOLVE_RATE_KEY: float(solved), "reward/objective": float(solved)}
    return RolloutResult(
        "p", Trajectory(total_reward=float(solved), info=info), total_reward=float(solved), metrics=metrics
    )


def _quality(drawing: Drawing) -> int:
    return int(drawing.rows[1:])


def _by_quality(model: str, request: str, a: Drawing, b: Drawing) -> float:
    """Prefers the better drawing at 0.9, whatever side it is on."""
    return 0.9 if _quality(a) > _quality(b) else 0.1


def _reward(tmp_path: Path, judge=_by_quality, **config: Any) -> SpriteArtReward:
    return SpriteArtReward(SpriteRewardConfig(**{"judges": ("j1", "j2"), **config}), tmp_path / "bank", G, judge)


# ------------------------------------------------------------------------------------------------- sheet and judge


def test_a_probe_row_decodes_to_its_pixels_and_the_sheet_scales_them() -> None:
    row = SpriteRow.from_probe(
        {"name": "imp_idle", "role": "monster", "palette": {"0": "00000000", "1": "c81e1eff"}, "frames": [["01"]]}
    )
    assert row.frames == [[[CLEAR, RED]]]
    sheet = build_sheet([row])
    assert len(sheet) == SCALE + 2 * MARGIN and len(sheet[0]) == 2 * SCALE + 2 * MARGIN
    assert sheet[MARGIN][MARGIN + SCALE] == RED  # the red pixel, enlarged
    assert sheet[MARGIN][MARGIN] in CHECKER  # the transparent one shows the checkerboard


def test_the_png_holds_the_sheet_pixels() -> None:
    rows = [[RED, CLEAR], [CLEAR, RED]]
    png = encode_png(rows)
    idat = png[png.index(b"IDAT") + 4 : png.index(b"IEND") - 8]
    assert zlib.decompress(idat) == b"\x00" + bytes(RED + CLEAR) + b"\x00" + bytes(CLEAR + RED)


class _Session:
    def __init__(self, status: int, reply: dict) -> None:
        self.status, self.reply, self.bodies = status, reply, []

    def post(self, url: str, json: dict, timeout: float):  # noqa: A002 - requests' own keyword
        self.bodies.append(json)
        status, reply = self.status, self.reply
        return type("Resp", (), {"ok": status == 200, "status_code": status, "text": "no", "json": lambda s: reply})()


def test_decide_asks_for_a_against_b_and_returns_p_a() -> None:
    answer = {"type": "choice", "choice": "B", "probabilities": {"A": 0.25, "B": 0.75}}
    session = _Session(200, {"answers": {"preferred": answer}})
    verdict = decide(session, "judge", "an imp", _drawing(1), _drawing(2))
    assert verdict["p_a"] == 0.25 and verdict["choice"] == "B"
    state = session.bodies[0]["state"]
    assert state[0] == "Requested: an imp" and state[1].startswith("Drawing A, rows top to bottom: q1")


def test_a_refused_call_gives_no_probability_and_does_not_raise() -> None:
    verdict = decide(_Session(400, {}), "judge", "an imp", _drawing(1), _drawing(2))
    assert verdict["p_a"] is None and verdict["error"].startswith("HTTP 400")


# ------------------------------------------------------------------------------------------------------------ bank


def test_the_bank_holds_one_copy_of_a_sheet() -> None:
    bank = SpriteBank()
    first = bank.add([_sheet("t", 0, 0, _drawing(1)), _sheet("t", 0, 1, _drawing(1))])
    assert len(first) == 1 and len(bank) == 1
    assert bank.add([_sheet("t", 1, 0, _drawing(1))]) == []


def test_references_favour_later_sheets_and_skip_excluded_ones() -> None:
    sheets = [_sheet("t", step, 0, _drawing(step)) for step in range(4)]
    bank = SpriteBank(sheets)
    rng = random.Random(0)
    counts = [0] * 4
    for _ in range(4000):
        (pick,) = bank.references("t", 1, rng, exclude=set())
        counts[pick.step] += 1
    assert counts == sorted(counts) and counts[3] > 3 * counts[0]  # weights 1:2:3:4
    picked = bank.references("t", 5, rng, exclude={sheets[3].digest})
    assert sorted(s.step for s in picked) == [0, 1, 2]
    assert bank.references("other", 2, rng, exclude=set()) == []


def test_a_saved_bank_loads_back_and_drops_steps_from_the_resume_step(tmp_path: Path) -> None:
    sheets = [_sheet("t", step, step % G, _drawing(step)) for step in (0, 1, 3, 5)]
    SpriteBank.save(tmp_path, sheets[:2])
    SpriteBank.save(tmp_path, sheets[2:])
    assert SpriteBank.load(tmp_path).sheets() == sheets
    assert [s.step for s in SpriteBank.load(tmp_path, before_step=3).sheets()] == [0, 1]
    SpriteBank.save(tmp_path, sheets[:1], replace=True)
    assert SpriteBank.load(tmp_path).sheets() == sheets[:1]


# ---------------------------------------------------------------------------------------------------------- reward


def test_a_solved_group_is_scored_by_how_its_sheets_compare(tmp_path: Path) -> None:
    quality = (3, 1, 8, 6, 2, 7, 4, 5)
    results = [_result(_drawing(q)) for q in quality]
    _reward(tmp_path).apply(results, step=0)
    bonus = [r.metrics[REWARD_COMPONENT] for r in results]
    # The best beats both its neighbours and the worst loses to both, whatever the ring and the sides drawn; the
    # others depend on who sits beside them (a strong neighbour still leaves them its continuous share).
    assert bonus[quality.index(8)] == pytest.approx(0.9) and bonus[quality.index(1)] == pytest.approx(0.1)
    assert all(b in (pytest.approx(0.1), pytest.approx(0.5), pytest.approx(0.9)) for b in bonus)
    for r, b in zip(results, bonus, strict=True):
        assert r.total_reward == pytest.approx(1.0 + b) and r.trajectory.total_reward == pytest.approx(1.0 + b)
        assert r.trajectory.info[REWARD_COMPONENTS_KEY][REWARD_COMPONENT] == b
        components = sum(v for k, v in r.metrics.items() if k.startswith("reward/"))
        assert components == pytest.approx(r.total_reward)  # no composition residue
        assert r.metrics[JUDGED_METRIC] == 1.0 and r.metrics[FAILED_CALLS_METRIC] == 0.0


def test_the_side_a_drawing_is_shown_on_is_undone(tmp_path: Path) -> None:
    """A judge that always picks A at 0.8 favours no rollout: each one's mean P(win) is near 0.5."""
    results = [_result(_drawing(q)) for q in range(1, G + 1)]
    _reward(tmp_path, judge=lambda *_: 0.8, weight=1.0).apply(results, step=0)
    bonus = [r.metrics[REWARD_COMPONENT] for r in results]
    assert all(0.2 <= b <= 0.8 for b in bonus) and sum(bonus) / G == pytest.approx(0.5)


def test_ring_and_references_make_three_comparisons_per_member_per_judge(tmp_path: Path) -> None:
    calls: list[tuple] = []

    def judge(model: str, request: str, a: Drawing, b: Drawing) -> float:
        calls.append((model, request))
        return _by_quality(model, request, a, b)

    reward = _reward(tmp_path, judge=judge)
    reward.apply([_result(_drawing(q)) for q in range(1, G + 1)], step=0)  # empty bank: the ring alone
    assert len(calls) == G * 2  # G ring pairs, two judges
    calls.clear()
    reward.apply([_result(_drawing(q)) for q in range(G + 1, 2 * G + 1)], step=1)  # the bank now holds step 0's sheets
    assert len(calls) == (G + 2 * G) * 2
    assert {request for _, request in calls} == {"Add an imp. Look: a small red imp."}


def test_a_group_with_an_unsolved_rollout_is_not_judged_but_its_solved_ones_join_the_bank(tmp_path: Path) -> None:
    calls = []
    results = [_result(_drawing(q)) for q in range(1, G)] + [_result(None, solved=False)]
    reward = _reward(tmp_path, judge=lambda *args: calls.append(args) or 0.5)
    reward.apply(results, step=0)
    assert not calls
    assert all(REWARD_COMPONENT not in r.metrics and r.metrics[JUDGED_METRIC] == 0.0 for r in results)
    assert [r.total_reward for r in results] == [1.0] * (G - 1) + [0.0]
    assert [(s.step, s.member) for s in reward.bank.sheets("new_monsters-imp")] == [(0, m) for m in range(G - 1)]
    assert len(SpriteBank.load(tmp_path / "bank")) == G - 1


def test_a_member_no_call_scores_leaves_the_whole_group_unrewarded(tmp_path: Path) -> None:
    results = [_result(_drawing(q)) for q in range(1, G + 1)]
    blind = results[2].trajectory.info[SPRITES_KEY]["rows"]
    _reward(tmp_path, judge=lambda m, r, a, b: None if blind in (a.rows, b.rows) else 0.6).apply(results, step=0)
    assert all(REWARD_COMPONENT not in r.metrics for r in results)
    assert [r.total_reward for r in results] == [1.0] * G


def test_a_resumed_run_drops_the_bank_sheets_of_the_steps_it_trains_again(tmp_path: Path) -> None:
    bank_dir = tmp_path / "bank"
    SpriteBank.save(bank_dir, [_sheet("new_monsters-imp", step, 0, _drawing(step)) for step in (0, 4, 5, 6)])
    reward = _reward(tmp_path)
    reward.apply([_result(None, solved=False) for _ in range(G)], step=5)
    assert [s.step for s in reward.bank.sheets()] == [0, 4]
    assert [s.step for s in SpriteBank.load(bank_dir).sheets()] == [0, 4]


@pytest.mark.parametrize(
    "config", [{"judges": ()}, {"references": -1}, {"weight": float("nan")}, {"concurrency": 0}, {"seed_bank": "x"}]
)
def test_a_bad_sprite_reward_setting_is_refused(config: dict) -> None:
    with pytest.raises((ValueError, TypeError)):
        SpriteRewardConfig(**config)


def test_weight_zero_builds_no_reward_and_needs_no_key(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(API_KEY_VARIABLE, raising=False)
    assert build_sprite_reward(SpriteRewardConfig(weight=0.0), str(tmp_path), G) is None
    assert not (tmp_path / "sprite_bank").exists()
    with pytest.raises(RuntimeError, match=API_KEY_VARIABLE):
        build_sprite_reward(SpriteRewardConfig(weight=1.0), str(tmp_path), G)


def test_the_drawing_the_env_attaches_is_what_the_judges_get() -> None:
    rows = [SpriteRow("imp_idle", "monster", [[[RED]]]), SpriteRow("imp_fire", "projectile", [[[RED]], [[RED]]])]
    drawing = build_drawing(rows)
    assert drawing.rows == "1. imp_idle (monster, 1 frame); 2. imp_fire (projectile, 2 frames)"
    assert drawing.sheet == encode_png(build_sheet(rows))


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
