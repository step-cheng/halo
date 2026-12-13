# Dungeon Environment

`DungeonSweEnvironment` (`halo/environments/tasks/dungeon/environment.py`, registry name `dungeon_swe`) is the [SWE environment](swe.md) over a copy of the dungeon game in `game/`: the model edits the game with the `swe` tools, and the episode is graded on what the edited game does.

- Each episode's workspace starts as `game/` at `game_ref`, read from git, so the checkout's `.git` must be present at run time.
- Every command the model and the grader run is confined to the workspace by Landlock (`landlock_exec.py`) unless `sandbox_backend` says otherwise.
- The game's tests and the grader need pygame-ce, which the image lacks: `pydeps.py` unpacks it from the wheels in `game/vendor/` into the temp folder.
- The episode's diff is kept in the trajectory info as `dungeon_patch`, beside `dungeon_grade` and `dungeon_base_commit`. A solved new monster's or new weapon's sprite sheet is kept as `dungeon_sprites`, with its subject.

## Configuration

```yaml
environment_type: dungeon_swe
max_turns: 40
context_fields: [task]
environment_kwargs:
  task_reward: binary
  hint: agents
```

| Knob | Default | Effect |
|---|---|---|
| `game_ref` | `HEAD` | The commit the workspace copies `game/` from; `worktree` copies it as it is on disk |
| `task_reward` | `binary` | `binary`: 1 when every check passes and nothing else changed; `partial`: the grader's score in [0, 1] |
| `hint` | `agents` | What is appended to the system prompt: `none`, `readme`, `agents` or `guide` |
| `reasoning_history` | `last` | `all` sends every earlier turn's reasoning back (needs `carry_reasoning: true`) |
| `sandbox_backend` | `landlock` | `local` runs unconfined; any other backend goes to Halo's [sandbox](../sandbox.md) |
| `code_timeout` | `60.0` s | Wall-clock cap per tool call |
| `grade_timeout` | `300.0` s | Wall-clock cap per grade |
| `max_observation_chars` | `16384` | Tool output kept per turn |
| `sprite_reward` | unset | The [sprite-art reward](#sprite-art-reward)'s settings; unset, there is none |

`max_turns` defaults to the class's own budget, 20 ([registry](../README.md#registry)).

## Reward

A row whose context carries a `task` (pass `context_fields: [task]`) is graded by the task grader, `halo/environments/tasks/dungeon/grading.py`:

1. **Gate**, else 0: the grader's files are untouched, the game's original tests pass (minus the tests the task breaks by design), the game renders headless, and no name is undefined.
2. **Checks**: each task area's `probe.py` runs inside the workspace and prints measurements; the task's family checks them.
3. **Collateral**: every behaviour the task did not ask to change must measure as on the unchanged game.

A row without a `task` passes when the episode changed the game and every original test passes.

## Sprite-art reward

`sprite_reward` adds a trainer-side reward for how a new monster or a new weapon looks, on top of the task reward (`halo/environments/tasks/dungeon/sprite_reward.py`):

- **What is judged.** The area's probe prints the sprites as the game draws them, through `sprite_rows` in `probe_lib.py`. For a new monster that is its own sprites and those of any new projectile it shoots. For a new weapon it is the gun's sprites, unless the gun is still the pistol, and those of each new projectile kind it shoots. The shipped bullet and arrow are left out. The environment renders the rows into one sheet with `sprite_judge.py`: a row per `SPRITES` entry, 14x, over a checkerboard.
- **When.** Only a group whose every rollout solved its task. A group with any unsolved rollout keeps its task reward alone, so the model learns the code first.
- **How.** The judges of the sheet's subject, on OpenRouter's Decisions API, read that subject's instructions in `TASKS`; the weapon's describe a gun drawn pointing right and say nothing of animation. They compare each rollout with its two neighbours in a shuffled ring of its group, and with `references` sheets of the task's bank, newer sheets likelier. Each comparison is one call per judge, sides at random. A rollout gains its subject's `weight` times its mean P(win) over its comparisons and the judges. A failed call drops out of the mean; a rollout left with no comparison leaves its whole group without the reward that step.
- **The bank.** Every solved rollout's sheet joins its task's bank, whether or not its group was judged. Every rank holds the whole bank; global rank 0 keeps it in `output_dir/sprite_bank/` (`sprite_bank.py`). A new run starts with an empty bank, so a task's first judged group compares within the ring alone. A resumed run drops the sheets of the steps it trains again.

| Key | Default | Effect |
|---|---|---|
| `judges` | `REWARD_JUDGES` | OpenRouter model ids, averaged: one list for both subjects, or `{monster: [...], weapon: [...]}`, a subject left out getting `REWARD_JUDGES` |
| `references` | `2` | Bank sheets each rollout is compared with |
| `weight` | `1.0` | Scale of the mean P(win): one value for both subjects, or `{monster: ..., weapon: ...}`, a subject left out getting `1.0`. A subject at `0` is never judged, though its solved sheets still join the bank; with both at `0` there is no judge call and no bank |
| `concurrency` | `16` | Judge calls in flight per rank |

The trainer needs `OPENROUTER_API_KEY` in its environment. A rollout's row needs its `task` (`context_fields: [task]`). Besides `reward/sprite_art`, each subject logs two metrics. `sprite/<subject>/judged` is set on every rollout of a group with a solved sheet, 1 when the group was rewarded. `sprite/<subject>/art` is each rewarded rollout's bonus.

`judge/judge_sprites.py` checks the judges against hand-labelled rollout pairs from `judge/build_rollout_pairs.py`: `--area new_weapons` takes each rollout's sprites from the area's probe, as the reward does, and `--within` pairs each model with itself.

## Task areas

Each area is a package under `halo/environments/tasks/dungeon/` with its own grader, `<area>/grading.py`, which registers the area and its task families:

| Area | Families | Spec |
|---|---|---|
| `monsters` | changes to the shipped wolf and troll, sampled with reference solutions | sampled parameters |
| `weapons` | changes to the hero's pistol, sampled with reference solutions | sampled parameters |
| `new_monsters` | a new monster kind from a hand-written prompt | words of the scales in `game/src/monster_design.md`, numbers or ranges |
| `new_weapons` | a new weapon in place of the pistol, from a hand-written prompt | words of the scales in `game/src/weapon_design.md`, numbers or ranges |

`scripts/environments/dungeon/tasks_cli.py` generates task rows (`generate`), grades a patch (`grade`) and proves the reference solutions (`reference`).

## Running

- `scripts/environments/dungeon/eval_dungeon.py` evaluates a served model on prompt files or task rows (a wrapper over `scripts/environments/inference/eval_env.py`).
- `scripts/environments/dungeon/dungeon_mcp.py` serves the same tools over MCP to `claude -p`.
- `scripts/environments/dungeon/run_harness.sh` and the `eval_*.sbatch` jobs run either on a cluster; results go to `runs/`.

## Tests

`tests/cpu/environments/dungeon/` holds the family checks on hand-built measurements, the task format, and the sprite-art reward with a scripted judge (`test_sprite_reward.py`). `test_grading.py` grades reference solutions on real game workspaces and runs only when `TASKS_GAME_PYTHON` names an interpreter with pytest and pygame-ce.
