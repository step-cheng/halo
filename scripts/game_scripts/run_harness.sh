#!/bin/bash
# Game prompts through the dungeon_swe environment (Halo's swe tools, loop and grader).
# Run inside the Halo image (enter_halo.sh), from anywhere:
#   bash scripts/game_scripts/run_harness.sh claude [model]           # claude -p on your login
#   bash scripts/game_scripts/run_harness.sh vllm <base_url> <model> [eval_env flags]  # a served model, e.g. Glimmer
# Settings from the environment:
#   PROMPT     files or folders under game/prompts, space-separated (default easy/easy0; PROMPT=easy runs every
#              easy prompt as one eval, sharing the server)
#   RUN        output name: game/runs/<RUN>-<model>-halo-v1 (default: PROMPT)
#   MAX_TURNS  default 20, the training config's max_turns
#   EFFORT     reasoning_effort sent to the model (default high; empty sends none, for a template with no such level)
#   HINT       extra system-prompt help: none (default), readme (read README.md first) or guide (how to add a monster)
#   SANDBOX    where the model's commands run: landlock (default, confined to the episode's folder) or local (unconfined)
# Then, on the laptop: python game/tools/sandbox.py try game/runs/<run>/<prompt>-s<N>   (plays it, then cleans up)
PROMPT=${PROMPT:-easy/easy0}
set -euo pipefail
cd "$(dirname "$0")/../.."
[ "${HALO_IN_CONTAINER:-}" = 1 ] || { echo "run inside the Halo image (enter_halo.sh)" >&2; exit 1; }

max_turns=${MAX_TURNS:-20}
run=${RUN:-$PROMPT}
effort=${EFFORT-high}
env_kwargs="{\"hint\": \"${HINT:-none}\""
[ -z "$effort" ] || env_kwargs+=", \"reasoning_effort\": \"$effort\""
[ -z "${SANDBOX:-}" ] || env_kwargs+=", \"sandbox_backend\": \"$SANDBOX\""
env_kwargs+="}"

case "${1:-claude}" in
claude)
    model=${2:-opus}
    python scripts/game_scripts/dungeon_mcp.py run \
        --prompt-file game/prompts/${PROMPT}.md \
        --out-dir "game/runs/${run}-$model-halo-v1" \
        --model "$model" --max-turns "$max_turns"
    ;;
vllm)
    base_url=${2:?give the server url, e.g. http://localhost:8000/v1}
    base_url=${base_url%/}
    [[ $base_url == */v1 ]] || base_url=$base_url/v1  # the OpenAI client appends only /chat/completions
    model=${3:?give the served model name}
    shift 3  # anything after the model passes through to eval_env.py, e.g. --max_workers 24
    prompts=()
    for name in $PROMPT; do  # a folder runs every .md in it
        path=game/prompts/$name
        [ -d "$path" ] || path=$path.md
        prompts+=("$path")
    done
    python scripts/game_scripts/eval_dungeon.py \
        --prompts "${prompts[@]}" \
        --base_url "$base_url" --model "$model" \
        --max_turns "$max_turns" --env_kwargs "$env_kwargs" \
        --temperature 1.0 --top_p 0.95 --num_samples 4 \
        --patch_dir "game/runs/${run}-$(basename "$model")-halo-v1" "$@"
    ;;
*)
    echo "usage: $0 claude [model] | vllm <base_url> <model>" >&2
    exit 1
    ;;
esac
