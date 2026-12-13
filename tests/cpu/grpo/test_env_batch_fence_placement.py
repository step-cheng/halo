#!/usr/bin/env python
"""Each batch-construction failure is raised at its own phase's fence. A wedged rank fenced later pays a whole
synchronous round while its peers wait; a row failure fenced later runs a collective forward on a refused batch."""

from collections import deque
from types import SimpleNamespace

import pytest
import torch

from halo.trainers.grpo.environmental.step_batch import BatchBuildFence
from tests.common.env_grpo_batch import batch_host, episode, row


class _RecordingFence(BatchBuildFence):
    def __init__(self, events: list[str]):
        super().__init__()
        self._events = events

    def reject(self) -> None:
        self._events.append("fence")
        super().reject()


def _round(events: list[str], *, row_error: bool = False, wedged_prefetch: bool = False):
    """A train round of two episodes through the real round entry, logging each phase into ``events``."""
    host = batch_host([row([6]), row([7])], torch.full((2, 1), -1.0), training=True, is_correction=True)
    host._batch_errors = _RecordingFence(events)
    host.accelerator = SimpleNamespace(gather=lambda x: x, device=torch.device("cpu"), is_main_process=False)
    host.args.report_to = []
    host.state = SimpleNamespace(global_step=1)
    host._group_random_effort = False
    host._tokenizer = None  # read only for thinking text, which these episodes carry none of
    host._broadcast_object_from_tp_leader = lambda results: results
    host._is_tp_follower = lambda: False
    host._log_rollout_metrics = lambda results, mode, reasoning_tokens: None
    host._loop = SimpleNamespace(run_until_complete=lambda results: results)

    def collect(prompts, contexts):
        events.append("rollout")
        return [episode(1.0), episode(0.0)]

    host._rollout_manager = SimpleNamespace(collect_rollouts=collect)
    tokenize, forward = host._tokenize_step_rows, host._get_per_token_logps_and_entropies

    def tokenize_rows(results):
        events.append("tokenize")
        if row_error:
            host._batch_errors.record("Trajectory over the context window")
        return tokenize(results)

    def recompute_forward(*args, **kwargs):
        events.append("recompute forward")
        return forward(*args, **kwargs)

    host._tokenize_step_rows, host._get_per_token_logps_and_entropies = tokenize_rows, recompute_forward
    host._prefetch_enabled = wedged_prefetch
    if wedged_prefetch:
        host._prefetch_pending = deque([(["task", "task"], [None, None])])
        host._try_get_prefetched_results = lambda: None

        def wait_on_a_wedged_worker():
            host._batch_errors.record("the prefetch pipeline is wedged")
            return None

        host._wait_for_inflight_prefetch = wait_on_a_wedged_worker
    return host


_TASKS = [{"prompt": "task"}, {"prompt": "task"}]


def test_the_tool_call_watch_reads_each_round_while_armed_before_it_is_built():
    """Past the leader's broadcast, so every group rank reads one round, and before the forward a wrong parser wastes."""
    events = []
    host = _round(events)
    host._tool_call_watch = SimpleNamespace(armed=True, observe=lambda results: events.append("watch"))
    host._collect_and_score_rollouts(_TASKS)
    assert events.index("rollout") < events.index("watch") < events.index("tokenize")

    events.clear()
    host._tool_call_watch.armed = False
    host._collect_and_score_rollouts(_TASKS)
    assert "watch" not in events


def test_a_round_joins_the_fence_at_each_phase_boundary():
    events = []
    _round(events)._collect_and_score_rollouts(_TASKS)
    assert events == ["fence", "fence", "rollout", "tokenize", "fence", "recompute forward"]


def test_a_wedged_prefetch_is_raised_before_the_synchronous_fallback():
    events = []
    with pytest.raises(ValueError, match="wedged"):
        _round(events, wedged_prefetch=True)._collect_and_score_rollouts(_TASKS)
    assert events == ["fence", "fence"], "the wedged rank rolled out a synchronous round first"


def test_a_row_failure_is_raised_before_the_recompute_forward():
    events = []
    with pytest.raises(ValueError, match="context window"):
        _round(events, row_error=True)._collect_and_score_rollouts(_TASKS)
    assert events == ["fence", "fence", "rollout", "tokenize", "fence"]


def _with_group_reward(host, events: list[str], calls: list[tuple[int, int]]):
    """A group reward that adds 0.5 to the first rollout it gets, and a reward read that logs what it reads."""

    def apply(results, step):
        events.append("group reward")
        calls.append((len(results), step))
        if results:
            results[0].total_reward += 0.5

    host._group_reward = SimpleNamespace(apply=apply)
    read = host._build_rollout_rewards

    def read_rewards(results, *args, **kwargs):
        events.append(f"rewards read {results[0].total_reward}")
        return read(results, *args, **kwargs)

    host._build_rollout_rewards = read_rewards
    return host


def test_the_group_reward_changes_a_train_round_before_any_reward_is_read():
    """Before the reward read, so the degenerate-group drop and the advantages see it."""
    events, calls = [], []
    host = _with_group_reward(_round(events), events, calls)
    host._collect_and_score_rollouts(_TASKS)
    assert calls == [(2, 1)]  # the round's rollouts, at the step being trained
    assert events.index("rollout") < events.index("group reward") < events.index("tokenize")
    assert "rewards read 1.5" in events


def test_a_tp_follower_joins_the_group_reward_with_no_rollouts_and_reads_the_leaders():
    """Collective on every rank, but only the leader's rollouts are judged; the broadcast hands its rewards over."""
    events, calls = [], []
    host = _with_group_reward(_round(events), events, calls)
    host._is_tp_follower = lambda: True
    leader = [episode(1.5), episode(0.0)]
    host._broadcast_object_from_tp_leader = lambda results: leader if results is None else results
    host._collect_and_score_rollouts(_TASKS)
    assert calls == [(0, 1)] and "rollout" not in events
    assert "rewards read 1.5" in events


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
