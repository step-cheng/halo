#!/bin/bash

cd ~/halo-competition/halo-private

PROMPT=easy/easy0 bash scripts/game_scripts/run_harness.sh \
    vllm http://0.0.0.0:8000/v1 meta-models/Muse-Glimmer-30B

PROMPT=easy/easy1 bash scripts/game_scripts/run_harness.sh \
    vllm http://0.0.0.0:8000/v1 meta-models/Muse-Glimmer-30B

PROMPT=easy/easy2 bash scripts/game_scripts/run_harness.sh \
    vllm http://0.0.0.0:8000/v1 meta-models/Muse-Glimmer-30B

PROMPT=easy/easy3 bash scripts/game_scripts/run_harness.sh \
    vllm http://0.0.0.0:8000/v1 meta-models/Muse-Glimmer-30B

PROMPT=easy/easy4 bash scripts/game_scripts/run_harness.sh \
    vllm http://0.0.0.0:8000/v1 meta-models/Muse-Glimmer-30B

PROMPT=easy/easy5 bash scripts/game_scripts/run_harness.sh \
    vllm http://0.0.0.0:8000/v1 meta-models/Muse-Glimmer-30B