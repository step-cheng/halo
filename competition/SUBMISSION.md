# Submission

<!-- One page at most. This file says in words what submission.yaml says in fields, so keep the two in step:
update this file in the same commit as the manifest, and state no number here that the manifest does not hold. -->

## Track

- Track: ft-meta
- Model: meta-models/Muse-Glimmer-30B <!-- its Hub ID, for example openai/gpt-oss-20b: the same value as extra.model in submission.yaml -->
- Category (optimization tracks): <!-- data-processing | tokenization | sft-step-time | async-rl | weight-sync | other -->
- Reference row (optimization tracks): <!-- the row ID, the same value as extra.reference_row in submission.yaml -->
- Best-use tracks: nebius, baseten, modal, openrouter
- Team lead: <!-- @github-handle -->
- Branch of the public fork that holds the final code: work

## What changed and why

<!-- Three to six sentences: what you changed, where in Halo, and why it is better. -->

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

<!-- Anyone else's published work you reused, with links, or "nothing". The same entries as builds_on. -->

## Limits

<!-- Where it does not help, what it costs, what you did not test. -->

## Acknowledgment

<!-- Filled once per participant, after reading the Competition Terms and the README of this branch. -->

- Rules read and accepted by: @step-cheng, 2026-12-05
