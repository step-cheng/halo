#!/bin/bash
# Game prompts through the dungeon_swe environment (Halo's swe tools, loop and grader).
# Run inside the Halo image (enter_halo_ro.sh), from anywhere:
#   bash scripts/environments/dungeon/run_harness.sh claude [model]           # claude -p on your login (haiku, sonnet, opus)
#   bash scripts/environments/dungeon/run_harness.sh vllm <base_url> <model> [eval_env flags]  # a served model, e.g. Glimmer
# Settings from the environment:
#   PROMPT     files or folders under prompts/prototyping, space-separated (default easy/easy0; PROMPT=easy runs every
#              easy prompt as one eval, sharing the server)
#   RUN        output name: runs/<RUN>-<model>-halo-v1 (default: PROMPT)
#   MAX_TURNS  default 20, the training config's max_turns
#   EFFORT     reasoning_effort sent to the model (default high; empty sends none, for a template with no such level)
#   HINT       extra system-prompt help: agents (the environment's default: read AGENTS.md first), readme (read
#              README.md first), guide (how to add a monster, in the prompt itself) or none
#   SANDBOX    where the model's commands run: landlock (default, kept inside the episode's folder) or local
#   CARRY_REASONING  1 (default) sends each turn's reasoning back with the next request; 0 strips it, Halo's default
#                    (vllm only: Claude Code keeps its own context)
#   REASONING_HISTORY  with CARRY_REASONING=1, which turns' reasoning goes back: last (default, the latest turn only)
#                      or all (every turn's, as the Muse templates render a conversation); vllm only
#   NUM_SAMPLES  samples per prompt (default 4): --num_samples for vllm, --attempts for claude
#   TEMPERATURE, TOP_P  vllm sampling (default 1.0 and 0.95)
#   RUN_SUFFIX  appended to the vllm output folder name (default -halo-v1; empty for none)
# Then, on the laptop: python game/tools/sandbox.py try runs/<run>/<prompt>-s<N>   (plays it, then cleans up)
PROMPT=${PROMPT:-easy/easy0}
set -euo pipefail
cd "$(dirname "$0")/../../.."
[ "${HALO_IN_CONTAINER:-}" = 1 ] || { echo "run inside the Halo image (enter_halo_ro.sh)" >&2; exit 1; }

max_turns=${MAX_TURNS:-20}
run=${RUN:-$PROMPT}
effort=${EFFORT-high}
# An unset setting is left out, so the environment's own default applies.
kwargs=()
[ -z "${HINT:-}" ] || kwargs+=("\"hint\": \"$HINT\"")
[ -z "$effort" ] || kwargs+=("\"reasoning_effort\": \"$effort\"")
[ -z "${SANDBOX:-}" ] || kwargs+=("\"sandbox_backend\": \"$SANDBOX\"")
[ "${CARRY_REASONING:-1}" = 0 ] || kwargs+=("\"carry_reasoning\": true")
[ -z "${REASONING_HISTORY:-}" ] || kwargs+=("\"reasoning_history\": \"$REASONING_HISTORY\"")
num_samples=${NUM_SAMPLES:-4}
env_kwargs="{$(IFS=,; echo "${kwargs[*]}")}"
hint_flag=()
[ -z "${HINT:-}" ] || hint_flag=(--hint "$HINT")

prompts=()
for name in $PROMPT; do  # a folder runs every .md in it
    path=prompts/prototyping/$name
    [ -d "$path" ] || path=$path.md
    prompts+=("$path")
done

case "${1:-claude}" in
claude)
    model=${2:-opus}
    pids=()
    for file in $(find "${prompts[@]}" -name '*.md' | sort); do
        id=$(basename "$file" .md)
        (  # a subshell, so wait reports python's status (pipefail) and not sed's
            python scripts/environments/dungeon/dungeon_mcp.py run \
                --prompt-file "$file" --out-dir "runs/${run}-$model-halo-v1/$id" \
                --model "$model" --max-turns "$max_turns" "${hint_flag[@]}" --attempts "$num_samples" \
                2>&1 | sed "s|^|[$id] |"
        ) &
        pids+=($!)
    done
    status=0
    for pid in "${pids[@]}"; do wait "$pid" || status=1; done
    exit $status
    ;;
vllm)
    base_url=${2:?give the server url, e.g. http://localhost:8000/v1}
    base_url=${base_url%/}
    [[ $base_url == */v1 ]] || base_url=$base_url/v1  # the OpenAI client appends only /chat/completions
    model=${3:?give the served model name}
    shift 3  # anything after the model passes through to eval_env.py, e.g. --max_workers 24
    python scripts/environments/dungeon/eval_dungeon.py \
        --prompts "${prompts[@]}" \
        --base_url "$base_url" --model "$model" \
        --max_turns "$max_turns" --env_kwargs "$env_kwargs" \
        --temperature "${TEMPERATURE:-1.0}" --top_p "${TOP_P:-0.95}" --num_samples "$num_samples" --save_reasoning \
        --patch_dir "runs/${run}-$(basename "$model")${RUN_SUFFIX-"-halo-v1"}" "$@"
    ;;
*)
    echo "usage: $0 claude [model] | vllm <base_url> <model>" >&2
    exit 1
    ;;
esac
