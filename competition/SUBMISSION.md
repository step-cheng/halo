# Submission

<!-- One page at most. This file says in words what submission.yaml says in fields, so keep the two in step:
update this file in the same commit as the manifest, and state no number here that the manifest does not hold. -->

## Track

- Track: ft-meta
- Model: meta-models/Muse-Glimmer-30B <!-- its Hub ID, for example openai/gpt-oss-20b: the same value as extra.model in submission.yaml -->
- Category (optimization tracks): <!-- data-processing | tokenization | sft-step-time | async-rl | weight-sync | other -->
- Reference row (optimization tracks): <!-- the row ID, the same value as extra.reference_row in submission.yaml -->
- Best-use tracks: nebius, baseten, modal, openrouter
- Team lead: @step-cheng
- Branch of the public fork that holds the final code: work

## What changed and why

We post-trained Muse Glimmer 30B with Halo to act as a game-development agent: given a small Pygame dungeon crawler and
a request for a new monster or weapon, it writes the gameplay code and draws the sprites, graded by a programmatic
verifier that runs each requested behaviour in a headless game and the game's own tests. Training is SFT on
rejection-sampled teacher rollouts (Muse Spark Open, DeepSeek V4.1 Flash 1017 and Glimmer itself), then environment
GRPO (DAPO loss) on the dungeon tasks with a binary solve reward and, for its first steps, a pairwise sprite reward from
OpenRouter judges. The task environment lives in `halo/environments/tasks/dungeon/`, the recipes in
`examples/sft/muse_glimmer/` and `examples/grpo/environmental/muse_glimmer/vllm/`, and `competition/eval.sh` and
`competition/train.sh` run the eval and the training on the public Halo images.

## Result

Task success on the 100 held-out dungeon tasks (`prompts/eval.jsonl`), one rollout each, mean of eval seeds 0, 1 and 2,
on 2x H200: the base Muse Glimmer 30B solves 8.0%, SFT + GRPO checkpoint 22 solves 36.0% (training seed 42).

- New-monster tasks (50): 0.0% to 39.33%.
- New-weapon tasks (50): 16.0% to 32.66%.
- SFT checkpoint 93 alone, all 100 tasks: 39.66%, above the final GRPO checkpoint.

The sampling, turn budget and grading are in `result.conditions` of `submission.yaml`.

## How to reproduce

```bash
bash competition/eval.sh          # the trained adapter; `bash competition/eval.sh base` scores the base model, SEED=0|1|2
```

2 GPUs, measured on H200, about 60 minutes for the 100 tasks. Training, on one 4-GPU node: `bash competition/train.sh all`
(SFT, merge, then GRPO; GRPO's sprite reward needs `OPENROUTER_API_KEY`).

## What it builds on

Nothing beyond Halo itself and the third-party models named in the manifest (`meta-models/Muse-Glimmer-30B`, the
teacher models in `finetune.generated_with`, and the OpenRouter judges).

## Limits

- SFT alone scores slightly higher on the solve rate than SFT + GRPO (see `result.points`); we report the final GRPO
  checkpoint. A larger GRPO batch, which would make the gradient less noisy, is the next step.
- Two task types only (new monsters, new weapons) on one game; the sprites improve but are far from polished.
- `competition/eval.sh` and `competition/train.sh` were run here under apptainer on the same images; their docker
  launch line was not run. `train.sh` was checked by parsing its configs and a dry run, not by retraining.

## Acknowledgment

<!-- Filled once per participant, after reading the Competition Terms and the README of this branch. -->

- Rules read and accepted by: @step-cheng, 2026-12-05
