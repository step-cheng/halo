#!/bin/bash
# The snake prompt through the dungeon_swe environment (Halo's swe tools, loop and grader).
# Run inside the Halo image (enter_halo.sh), from anywhere:
#   bash scripts/game_scripts/run_harness.sh claude [model]           # claude -p on your login
#   bash scripts/game_scripts/run_harness.sh vllm <base_url> <model>  # a served model, e.g. Glimmer
# Then, on the laptop: python game/tools/sandbox.py new --patch <folder>/patch.diff --ref <base_commit>
set -euo pipefail
cd "$(dirname "$0")/../.."
[ "${HALO_IN_CONTAINER:-}" = 1 ] || { echo "run inside the Halo image (enter_halo.sh)" >&2; exit 1; }

max_turns=20  # keep equal to the training config's max_turns

case "${1:-claude}" in
claude)
    model=${2:-opus}
    python scripts/game_scripts/dungeon_mcp.py run \
        --prompt-file game/prompts/snake.md \
        --out-dir "game/runs/snake-$model-halo-v1" \
        --model "$model" --max-turns "$max_turns"
    ;;
vllm)
    base_url=${2:?give the server url, e.g. http://localhost:8000/v1}
    base_url=${base_url%/}
    [[ $base_url == */v1 ]] || base_url=$base_url/v1  # the OpenAI client appends only /chat/completions
    model=${3:?give the served model name}
    python scripts/game_scripts/eval_dungeon.py \
        --prompts game/prompts/snake.md \
        --base_url "$base_url" --model "$model" \
        --max_turns "$max_turns" --env_kwargs '{"reasoning_effort": "high"}' \
        --temperature 1.0 --top_p 0.95 --num_samples 4 \
        --patch_dir "game/runs/snake-$(basename "$model")-halo-v1"
    ;;
*)
    echo "usage: $0 claude [model] | vllm <base_url> <model>" >&2
    exit 1
    ;;
esac
