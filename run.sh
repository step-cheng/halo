#!/bin/bash

E="medium|medium-agents-v2|40|agents"
MODEL=meta-models/Muse-Glimmer-30B                      EVALS="$E" sbatch scripts/environments/dungeon/eval_vllm.sbatch
MODEL=nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16 EVALS="$E" sbatch scripts/environments/dungeon/eval_vllm.sbatch
MODEL=Qwen/Qwen3.8-27B                    MAX_WORKERS=12 EVALS="$E" sbatch scripts/environments/dungeon/eval_vllm.sbatch
MODEL=google/gemma-4-31B-it               MAX_WORKERS=12 EVALS="$E" sbatch scripts/environments/dungeon/eval_vllm.sbatch
for m in haiku sonnet opus; do MODEL=$m sbatch scripts/environments/dungeon/eval_claude.sbatch; done