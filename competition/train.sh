#!/bin/bash
# The submission's training on one 4-GPU H200 node, as it ran: SFT on the teacher traces, the SFT adapter folded into
# the base, then environment GRPO (2 vLLM servers + 2 trainer GPUs) to checkpoint 22, the submitted adapter.
#   bash competition/train.sh all          # or one stage: sft | merge | grpo
#   DRY_RUN=1 bash competition/train.sh all
# GRPO steps 1-13 add the sprite-art reward (OpenRouter judges: export OPENROUTER_API_KEY first); steps 14-22 resume
# from checkpoint 13 without it, as the submitted run did. Settings (defaults in brackets): OUT [$HALO_SCRATCH/glimmer-dungeon,
# else /tmp/glimmer-dungeon: data, checkpoints and logs, mounted at /outputs; ~250 GB], HALO_RUNTIME [docker | apptainer],
# HALO_IMAGE / VLLM_IMAGE [the public images; .sif paths under apptainer]. Score the result with competition/eval.sh.
set -euo pipefail

REPO=$(cd "$(dirname "$0")/.." && pwd)
DATASET=halo-comp-umd/glimmer-dungeon-sft-grpo
BASE_REVISION=1297fd7dfeac4598948a5d15886968435c81c2b7
SFT_CONFIG=examples/sft/muse_glimmer/muse-glimmer-30b-dungeon-lora-hub.yaml
GRPO_CONFIG=examples/grpo/environmental/muse_glimmer/vllm/muse-glimmer-30b-dungeon-grpo-lora-hub.yaml
GRPO_NO_SPRITE_CONFIG=examples/grpo/environmental/muse_glimmer/vllm/muse-glimmer-30b-dungeon-grpo-lora-hub-no-sprite.yaml
TEMPLATE=jinja-templates/muse-glimmer/muse-glimmer-reasoning-effort.jinja
SFT_DIR=/outputs/sft-muse-glimmer-30b-dungeon-lora-v2
MERGED=/outputs/glimmer-30b-sft-v2-ck93-merged
GRPO_DIR=/outputs/grpo-muse-glimmer-30b-dungeon-lora-64
SPRITE_STEPS=13
FINAL_STEP=22
OUT=${OUT:-${HALO_SCRATCH:-/tmp}/glimmer-dungeon}
HALO_RUNTIME=${HALO_RUNTIME:-docker}
HALO_IMAGE=${HALO_IMAGE:-public.ecr.aws/whitecircle/halo:hopper-1.3.0}
VLLM_IMAGE=${VLLM_IMAGE:-public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0}
TAG="glimmer-train-$$"

# The dungeon reads its game through git (rev-parse, archive), and git refuses a checkout another user owns, as the
# checkout is to a container's root: safe.directory above. A worktree's .git points outside the mount, so a clone is needed.
[ -d "$REPO/.git" ] || { echo "run from a full git clone: the dungeon environment reads game/ through git and $REPO/.git is not a folder" >&2; exit 1; }
mkdir -p "$OUT/logs"
OUT=$(cd "$OUT" && pwd)

# in_image <image> <gpu ids, comma-separated, or ""> <command...>: one command in an image, the checkout at /workspace and
# OUT at /outputs. Under docker the container takes the name $TAG-<n> so the exit trap can stop it.
in_image() {
    local image=$1 gpu_ids=$2 flags=()
    shift 2
    if [ -n "${DRY_RUN:-}" ]; then echo "[$HALO_RUNTIME $image gpus=${gpu_ids:-none}] $*"; return; fi
    if [ "$HALO_RUNTIME" = docker ]; then
        [ -z "$gpu_ids" ] || flags=(--gpus "\"device=$gpu_ids\"")
        docker run --rm --name "$TAG-$RANDOM" --network host --ipc=host --entrypoint "" "${flags[@]}" \
            --ulimit memlock=-1 --ulimit stack=67108864 --shm-size=128g --cap-add=SYS_PTRACE \
            --security-opt seccomp=unconfined -e OPENROUTER_API_KEY \
            -e GIT_CONFIG_COUNT=1 -e GIT_CONFIG_KEY_0=safe.directory -e GIT_CONFIG_VALUE_0=/workspace \
            -e HALO_IN_CONTAINER=1 -e PYTHONNOUSERSITE=1 -e PYTHONPATH=/workspace -e WANDB_MODE=disabled \
            -e HF_HOME=/outputs/hf -e HF_DATASETS_CACHE=/outputs/hf/datasets -e TMPDIR=/outputs/tmp \
            -e HALO_DATA_ROOT=/outputs -e VLLM_CACHE_ROOT=/outputs/cache/vllm -e XDG_CACHE_HOME=/outputs/cache -e PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True \
            -e DIST_NCCL_TIMEOUT_MINUTES=180 -e NCCL_P2P_LEVEL=NVL -e VLLM_SERVER_DEV_MODE=1 \
            -v "$REPO:/workspace" -v "$OUT:/outputs" -w /workspace "$image" "$@"
    else
        [ -z "$gpu_ids" ] || flags=(--nv --env CUDA_VISIBLE_DEVICES="$gpu_ids")
        APPTAINERENV_OPENROUTER_API_KEY=${OPENROUTER_API_KEY:-} apptainer exec "${flags[@]}" --cleanenv \
            --env GIT_CONFIG_COUNT=1 --env GIT_CONFIG_KEY_0=safe.directory --env GIT_CONFIG_VALUE_0=/workspace \
            --env HALO_IN_CONTAINER=1 --env PYTHONNOUSERSITE=1 --env PYTHONPATH=/workspace --env WANDB_MODE=disabled \
            --env HF_HOME=/outputs/hf --env HF_DATASETS_CACHE=/outputs/hf/datasets --env TMPDIR=/outputs/tmp \
            --env HALO_DATA_ROOT=/outputs --env VLLM_CACHE_ROOT=/outputs/cache/vllm --env XDG_CACHE_HOME=/outputs/cache --env PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True \
            --env DIST_NCCL_TIMEOUT_MINUTES=180 --env NCCL_P2P_LEVEL=NVL --env VLLM_SERVER_DEV_MODE=1 \
            --bind "$REPO:/workspace" --bind "$OUT:/outputs" --pwd /workspace "$image" "$@"
    fi
}

stop_all() {
    ! command -v docker >/dev/null || docker ps -q --filter "name=$TAG" | xargs -r docker rm -f >/dev/null 2>&1 || true
    local pid
    for pid in $(jobs -p); do kill "$pid" 2>/dev/null || true; done
    wait 2>/dev/null || true
}
trap stop_all EXIT

sft() {
    mkdir -p "$OUT/tmp"
    in_image "$HALO_IMAGE" "" python -c \
        "from huggingface_hub import snapshot_download; snapshot_download('$DATASET', repo_type='dataset', local_dir='/outputs/data')"
    in_image "$HALO_IMAGE" 0,1,2,3 torchrun --nproc_per_node=4 scripts/training/sft.py "$SFT_CONFIG"
}

merge() {
    in_image "$HALO_IMAGE" "" python scripts/after_training/merge_peft_adapters.py --adapter_dir "$SFT_DIR/checkpoint-93" \
        --output_dir "$MERGED" --streaming --base_revision "$BASE_REVISION"
}

# grpo_until <step> <config> [overrides...]: train until checkpoint <step> is published (trainer_state.json is written
# last), then stop the trainer; the LR schedule stays the recipe's 30-step one, as in the submitted run.
grpo_until() {
    local step=$1 config=$2
    shift 2
    if [ -n "${DRY_RUN:-}" ]; then in_image "$HALO_IMAGE" 2,3 torchrun --nproc_per_node=2 scripts/training/grpo/environmental.py "$config" "$@"; return; fi
    in_image "$HALO_IMAGE" 2,3 torchrun --nproc_per_node=2 scripts/training/grpo/environmental.py "$config" "$@" \
        >>"$OUT/logs/grpo-trainer.log" 2>&1 &
    local trainer=$!
    until [ -f "$OUT/${GRPO_DIR#/outputs/}/checkpoint-$step/trainer_state.json" ]; do
        kill -0 "$trainer" 2>/dev/null || { echo "GRPO trainer exited before checkpoint $step; see $OUT/logs/grpo-trainer.log" >&2; exit 1; }
        sleep 30
    done
    echo "checkpoint $step at $(date +%T); stopping the trainer"
    [ "$HALO_RUNTIME" != docker ] || docker ps -q --filter "name=$TAG" --filter "ancestor=$HALO_IMAGE" | xargs -r docker rm -f >/dev/null
    kill "$trainer" 2>/dev/null || true
    wait "$trainer" 2>/dev/null || true
}

grpo() {
    [ -n "${OPENROUTER_API_KEY:-}" ] || [ -n "${DRY_RUN:-}" ] ||
        { echo "export OPENROUTER_API_KEY: GRPO steps 1-$SPRITE_STEPS judge sprites on OpenRouter" >&2; exit 1; }
    mkdir -p "$OUT/tmp"
    local i
    for i in 0 1; do  # one server per GPU, on the merged SFT policy the trainer starts from; weights sync over NCCL
        in_image "$VLLM_IMAGE" "$i" vllm serve "$MERGED" --port $((8000 + i)) --max-model-len 131072 \
            --weight-transfer-config '{"backend": "nccl"}' --moe-backend triton --return-tokens-as-token-ids \
            --logprobs-mode processed_logprobs --enable-prefix-caching --enable-auto-tool-choice \
            --tool-call-parser muse_glimmer --reasoning-parser muse_glimmer --chat-template "/workspace/$TEMPLATE" \
            >"$OUT/logs/vllm-$i.log" 2>&1 &
    done
    if [ -z "${DRY_RUN:-}" ]; then
        for i in 0 1; do
            for _ in $(seq 180); do curl -sf "localhost:$((8000 + i))/health" >/dev/null && break; sleep 10; done
            curl -sf "localhost:$((8000 + i))/health" >/dev/null || { echo "vLLM $i not healthy; see $OUT/logs/vllm-$i.log" >&2; exit 1; }
        done
    fi
    grpo_until "$SPRITE_STEPS" "$GRPO_CONFIG"
    grpo_until "$FINAL_STEP" "$GRPO_NO_SPRITE_CONFIG" --resume_from_checkpoint="$GRPO_DIR/checkpoint-$SPRITE_STEPS"
    echo "submitted adapter: $OUT/${GRPO_DIR#/outputs/}/checkpoint-$FINAL_STEP (LoRA over $MERGED)"
}

case "${1:-}" in
sft) sft ;;
merge) merge ;;
grpo) grpo ;;
all) sft; merge; grpo ;;
*) echo "usage: bash competition/train.sh sft|merge|grpo|all" >&2; exit 1 ;;
esac
