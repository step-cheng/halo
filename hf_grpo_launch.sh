#!/bin/bash
# Environment GRPO on Hugging Face Jobs: one h200x4 job serving 4 vLLM servers (network alias vllm, ports 8000-8003)
# and one h200x4 trainer job, in one network group, billed to the account whose token is active (hf auth switch).
# The code is the snapshot CODE in the bucket, checkpoints and the sprite bank go to the bucket's OUT folder.
#   bash hf_grpo_launch.sh                                   # the run, from scratch or resuming OUT's last checkpoint
#   VLLM_GPUS=1 TRAIN_GPUS=2 TIMEOUT=45m OUT=grpo-hf-smoke \
#     EXTRA="--max_steps=1 --steps_per_generation=8 --gradient_accumulation_steps=8" bash hf_grpo_launch.sh  # smoke
# Settings (defaults in brackets): BUCKET [halo-comp-umd/glimmer-grpo], CODE [code/repo-<HEAD>.tgz, uploaded when
# missing], OUT [grpo-muse-glimmer-30b-dungeon-hf], TIMEOUT [3h30m, both jobs], EXTRA [trainer CLI overrides],
# VLLM_GPUS and TRAIN_GPUS [4 and 4; 1, 2 or 4 each, one vLLM server per GPU].
set -euo pipefail
cd "$(dirname "$0")"
BUCKET=${BUCKET:-halo-comp-umd/glimmer-grpo}
CODE=${CODE:-code/repo-$(git rev-parse --short=8 HEAD).tgz}
OUT=${OUT:-grpo-muse-glimmer-30b-dungeon-hf}
TIMEOUT=${TIMEOUT:-3h30m}
VLLM_GPUS=${VLLM_GPUS:-4}
TRAIN_GPUS=${TRAIN_GPUS:-4}
flavor() { [ "$1" = 1 ] && echo h200 || echo "h200x$1"; }
GROUP=${GROUP:-glimmer-grpo-$(date +%m%d%H%M)}
CONFIG=examples/grpo/environmental/muse_glimmer/vllm/muse-glimmer-30b-dungeon-grpo-lora-hf.yaml
VLLM_IMAGE=public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0
TRAIN_IMAGE=public.ecr.aws/whitecircle/halo:hopper-1.3.0

[ -z "$(git status --porcelain -- halo scripts prompts jinja-templates game "$CONFIG")" ] ||
    { echo "uncommitted changes under the code the jobs run: commit first" >&2; exit 1; }
if ! hf buckets ls "hf://buckets/$BUCKET/$CODE" 2>/dev/null | grep -qF "$CODE"; then   # ls succeeds on a missing path
    tmp=$(mktemp --suffix=.tgz); git archive --format=tar.gz -o "$tmp" HEAD
    hf buckets cp "$tmp" "hf://buckets/$BUCKET/$CODE"; rm -f "$tmp"
fi
OPENROUTER_API_KEY=$(set -a; . ./.env; printf %s "${OPENROUTER_API_KEY:-}")
[ -n "$OPENROUTER_API_KEY" ] || { echo "OPENROUTER_API_KEY is not in .env" >&2; exit 1; }
export OPENROUTER_API_KEY
HF_TOKEN=${HF_TOKEN:-$(hf auth token 2>/dev/null | tail -1)}   # the active saved token: jobs run, read and bill as it
[ -n "$HF_TOKEN" ] || { echo "no HF token: hf auth login" >&2; exit 1; }
export HF_TOKEN
echo "account $(hf auth whoami | head -1)  gpus vllm $VLLM_GPUS train $TRAIN_GPUS  group $GROUP  code $CODE  out $OUT  timeout $TIMEOUT  extra ${EXTRA:-}"

hf jobs run --detach --name "$GROUP-vllm" --flavor "$(flavor "$VLLM_GPUS")" --timeout "$TIMEOUT" \
    --network-group "$GROUP" --network-alias vllm --secrets HF_TOKEN \
    -e CODE="$CODE" -e VLLM_GPUS="$VLLM_GPUS" -v "hf://buckets/$BUCKET:/outputs" \
    "$VLLM_IMAGE" -- bash -c "$(cat hf_grpo_vllm.sh)"

hf jobs run --detach --name "$GROUP-trainer" --flavor "$(flavor "$TRAIN_GPUS")" --timeout "$TIMEOUT" \
    --network-group "$GROUP" --secrets HF_TOKEN --secrets OPENROUTER_API_KEY \
    -e CODE="$CODE" -e CONFIG="$CONFIG" -e OUT="/outputs/$OUT" -e EXTRA="${EXTRA:-}" \
    -e VLLM_GPUS="$VLLM_GPUS" -e TRAIN_GPUS="$TRAIN_GPUS" \
    -v "hf://buckets/$BUCKET:/outputs" \
    "$TRAIN_IMAGE" -- bash -c "$(cat hf_grpo_trainer.sh)"
