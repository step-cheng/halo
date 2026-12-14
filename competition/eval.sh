#!/bin/bash
# Score a model on the 100 held-out dungeon tasks (prompts/eval.jsonl: 50 new monsters, 50 new weapons), one rollout
# each, on one node. vLLM (the public halo:vllm image) serves Muse Glimmer 30B, with an adapter beside it, and the
# Halo image runs eval_dungeon.py under the eval config, then prints the solve rate overall and per task type.
#   bash competition/eval.sh                                   # the submission's adapter (GRPO ck22, SFT folded in)
#   bash competition/eval.sh base                              # the Hub base model
#   SEED=1 bash competition/eval.sh halo-comp-umd/glimmer-30b-sft-v2-ck93-lora
# Settings (defaults in brackets): SEED [0], NUM_EXAMPLES [0 = all 100], NUM_SAMPLES [1], GPUS [2: one vLLM
# engine copy each], GPU_IDS [0..GPUS-1], PORT [8000], MAX_WORKERS [32: parallel episodes, CPU-bound],
# OUT [$HALO_SCRATCH/dungeon-eval, else /tmp/dungeon-eval: outputs, outside the repo], HF_CACHE [$OUT/hf: ~60 GB],
# HALO_RUNTIME [docker | apptainer], HALO_IMAGE / VLLM_IMAGE [the public images; .sif paths under apptainer].
# Needs no token: the base, the adapters and the tasks are public. Results: $OUT/<run>/results.json and
# trajectories.jsonl, one folder per episode (patch.diff, result.json).
set -euo pipefail

REPO=$(cd "$(dirname "$0")/.." && pwd)
BASE_MODEL=meta-models/Muse-Glimmer-30B
BASE_REVISION=1297fd7dfeac4598948a5d15886968435c81c2b7
CONFIG=examples/grpo/environmental/muse_glimmer/vllm/muse-glimmer-30b-dungeon.yaml
TEMPLATE=jinja-templates/muse-glimmer/muse-glimmer-reasoning-effort.jinja
ADAPTER=${1:-halo-comp-umd/glimmer-30b-sft-grpo-ck22-lora}
SEED=${SEED:-0}
GPUS=${GPUS:-2}
GPU_IDS=${GPU_IDS:-$(seq -s, 0 $((GPUS - 1)))}
PORT=${PORT:-8000}
OUT=${OUT:-${HALO_SCRATCH:-/tmp}/dungeon-eval}
HALO_RUNTIME=${HALO_RUNTIME:-docker}
HALO_IMAGE=${HALO_IMAGE:-public.ecr.aws/whitecircle/halo:hopper-1.3.0}
VLLM_IMAGE=${VLLM_IMAGE:-public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0}
if [ "$ADAPTER" = base ]; then NAME=glimmer-30b-base; else NAME=$(basename "$ADAPTER"); fi
RUN=${RUN:-$NAME-seed$SEED}
TAG="dungeon-eval-$$"

# The dungeon reads its game through git (rev-parse, archive), and git refuses a checkout another user owns, as the
# checkout is to a container's root: safe.directory above. A worktree's .git points outside the mount, so a clone is needed.
[ -d "$REPO/.git" ] || { echo "run from a full git clone: the dungeon environment reads game/ through git and $REPO/.git is not a folder" >&2; exit 1; }
mkdir -p "$OUT" "${HF_CACHE:-$OUT/hf}"
OUT=$(cd "$OUT" && pwd)
HF=$(cd "${HF_CACHE:-$OUT/hf}" && pwd)
[ ! -e "$OUT/$RUN" ] || { echo "$OUT/$RUN exists; set RUN or OUT" >&2; exit 1; }
command -v curl >/dev/null || { echo "curl is needed on the host for the server's health check" >&2; exit 1; }
echo "model $BASE_MODEL  adapter $ADAPTER  seed $SEED  gpus $GPU_IDS  port $PORT  runtime $HALO_RUNTIME  out $OUT/$RUN"

# in_image <image> <gpus: 0|1> <command...>: run one command in an image, the checkout at /workspace (read-only), OUT
# and the HF cache at their own paths. The eval's Landlock sandbox needs its syscalls, hence seccomp=unconfined.
in_image() {
    local image=$1 gpus=$2 flags=()
    shift 2
    if [ "$HALO_RUNTIME" = docker ]; then
        [ "$gpus" = 0 ] || flags=(--gpus "\"device=$GPU_IDS\"")
        docker run --rm --name "$TAG-$RANDOM" --network host --ipc=host --entrypoint "" "${flags[@]}" \
            --security-opt seccomp=unconfined \
            -e GIT_CONFIG_COUNT=1 -e GIT_CONFIG_KEY_0=safe.directory -e GIT_CONFIG_VALUE_0=/workspace \
            -e HALO_IN_CONTAINER=1 -e PYTHONNOUSERSITE=1 -e PYTHONPATH=/workspace -e HF_HOME="$HF" \
            -e VLLM_CACHE_ROOT="$OUT/cache/vllm" -e XDG_CACHE_HOME="$OUT/cache" \
            -v "$REPO:/workspace:ro" -v "$OUT:$OUT" -v "$HF:$HF" -w /workspace "$image" "$@"
    else
        # The server keeps the host's /dev/shm (no --contain); the harness gets its own home and /tmp.
        local work
        work=$(mktemp -d "${TMPDIR:-/tmp}/$TAG-XXXXXX")
        if [ "$gpus" = 0 ]; then flags=(--contain --workdir "$work"); else flags=(--nv); fi
        apptainer exec "${flags[@]}" --no-mount cwd --cleanenv \
            --env GIT_CONFIG_COUNT=1 --env GIT_CONFIG_KEY_0=safe.directory --env GIT_CONFIG_VALUE_0=/workspace \
            --env HALO_IN_CONTAINER=1 --env PYTHONNOUSERSITE=1 --env PYTHONPATH=/workspace --env HF_HOME="$HF" \
            --env VLLM_CACHE_ROOT="$OUT/cache/vllm" --env XDG_CACHE_HOME="$OUT/cache" \
            --env CUDA_VISIBLE_DEVICES="${CUDA_VISIBLE_DEVICES:-$GPU_IDS}" \
            --bind "$REPO:/workspace:ro" --bind "$OUT:$OUT" --bind "$HF:$HF" --pwd /workspace "$image" "$@"
        rm -rf "$work"
    fi
}

# 1. Weights into OUT's cache, so the server starts offline from local folders.
in_image "$HALO_IMAGE" 0 python -c "
import sys
from huggingface_hub import snapshot_download
base = snapshot_download('$BASE_MODEL', revision='$BASE_REVISION')
adapter = '' if '$ADAPTER' == 'base' else snapshot_download('$ADAPTER')
open('$OUT/.paths-$TAG', 'w').write(base + '\n' + adapter + '\n')
"
{ read -r BASE_PATH; read -r ADAPTER_PATH; } <"$OUT/.paths-$TAG"
rm -f "$OUT/.paths-$TAG"

SERVE=(vllm serve "$BASE_PATH" --served-model-name "$BASE_MODEL" --port "$PORT" --max-model-len 131072
    --data-parallel-size "$GPUS" --weight-transfer-config '{"backend": "nccl"}' --moe-backend triton
    --return-tokens-as-token-ids --logprobs-mode processed_logprobs --enable-prefix-caching --enable-auto-tool-choice
    --tool-call-parser muse_glimmer --reasoning-parser muse_glimmer --chat-template "/workspace/$TEMPLATE")
SERVED=$BASE_MODEL
if [ -n "$ADAPTER_PATH" ]; then
    SERVE+=(--enable-lora --max-lora-rank 32 --lora-modules "lora=$ADAPTER_PATH")
    SERVED=lora
fi

# 2. The server, in the background; stopped on any exit.
mkdir -p "$OUT/logs"
VLLM_LOG="$OUT/logs/vllm-$RUN.log"
echo "vllm log $VLLM_LOG"
in_image "$VLLM_IMAGE" 1 env HF_HUB_OFFLINE=1 VLLM_SERVER_DEV_MODE=1 \
    "${SERVE[@]}" >"$VLLM_LOG" 2>&1 &
VLLM_PID=$!
stop_server() {
    ! command -v docker >/dev/null || docker ps -q --filter "name=$TAG" | xargs -r docker rm -f >/dev/null 2>&1 || true
    kill "$VLLM_PID" 2>/dev/null || true
    wait "$VLLM_PID" 2>/dev/null || true
}
trap stop_server EXIT

# Loading the weights and capturing CUDA graphs takes minutes; give up after 30.
for _ in $(seq 180); do
    curl -sf "localhost:$PORT/health" >/dev/null && break
    kill -0 "$VLLM_PID" 2>/dev/null || { echo "vLLM exited during startup; see $VLLM_LOG" >&2; exit 1; }
    sleep 10
done
curl -sf "localhost:$PORT/health" >/dev/null || { echo "vLLM not healthy after 30 min; see $VLLM_LOG" >&2; exit 1; }
echo "vLLM up at $(date +%T)"

# 3. The eval, under the eval config's sampling, turn budget and environment; then the solve rates.
in_image "$HALO_IMAGE" 0 python scripts/environments/dungeon/eval_dungeon.py --training_config "$CONFIG" \
    --tasks prompts/eval.jsonl --base_url "http://localhost:$PORT/v1" --model "$SERVED" \
    --num_examples "${NUM_EXAMPLES:-0}" --num_samples "${NUM_SAMPLES:-1}" --max_workers "${MAX_WORKERS:-32}" \
    --seed "$SEED" --save_reasoning --save_partial \
    --output_path "$OUT/$RUN/results.json" --patch_dir "$OUT/$RUN"
in_image "$HALO_IMAGE" 0 python scripts/environments/dungeon/solve_rates.py "$OUT/$RUN" --json "$OUT/$RUN/solve_rates.json"
echo "eval finished at $(date +%T): $OUT/$RUN"
