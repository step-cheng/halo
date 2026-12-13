#!/bin/bash
# One node: vLLM serves the policy on the first VLLM_GPUS GPUs, one server each on ports 8000 up (vllm image,
# background), environment GRPO trains on the others (Halo image, torchrun), syncing weights over NCCL after each step.
#   sbatch sbatch_grpo.sh
#   EXTRA="--max_steps=1" sbatch sbatch_grpo.sh            # smoke test
# Settings: CONFIG [the dungeon LoRA recipe], MODEL [the merged SFT folder the recipe trains from: the servers must
# start from the same weights], VLLM_GPUS [2; the recipe's rollout_server_configs must list that many servers],
# EXTRA [CLI overrides].
#SBATCH --job-name=grpo-glimmer
#SBATCH --account=csd-sarahwie
#SBATCH --partition=csd-h200-cml
#SBATCH --nodelist=cml35
#SBATCH --qos=csd-huge-long   # the account QOS: huge-long caps a job at 256G, too little for activation offload
#SBATCH --gres=gpu:h200-sxm:4
#SBATCH --cpus-per-task=64
#SBATCH --mem=900g
#SBATCH --time=2-00:00:00
#SBATCH --output=/fs/nexus-scratch/scheng03/halo-competition/logs/%x-%j.out
set -euo pipefail

ROOT=/nfshomes/scheng03/halo-competition
MAIN=$ROOT/halo-private
RESULTS=/fs/nexus-scratch/scheng03/halo-competition
HF=/fs/nexus-projects/cot_monitor/HF_HOME
CONFIG=${CONFIG:-examples/grpo/environmental/muse_glimmer/vllm/muse-glimmer-30b-dungeon-grpo-lora.yaml}
export MODEL=${MODEL:-/scratch1/scheng03/glimmer-30b-sft-v2-ck93-merged}
export DP=1
VLLM_GPUS=${VLLM_GPUS:-2}
[ -f "$MODEL/config.json" ] || { echo "no model at $MODEL (node-local: merge it on this node first)" >&2; exit 1; }
IFS=, read -ra GPUS <<<"$CUDA_VISIBLE_DEVICES"
TRAIN_GPUS=$(IFS=,; echo "${GPUS[*]:$VLLM_GPUS}")
NPROC=$(( ${#GPUS[@]} - VLLM_GPUS ))
echo "node $(hostname)  server gpus ${GPUS[*]:0:$VLLM_GPUS}  train gpus $TRAIN_GPUS  model $MODEL  config $CONFIG  extra ${EXTRA:-none}"

VLLM_PIDS=()
for i in $(seq 0 $((VLLM_GPUS - 1))); do
    log=$RESULTS/logs/vllm-$SLURM_JOB_ID-$i.log
    echo "vllm $i: gpu ${GPUS[$i]} port $((8000 + i)) log $log"
    CUDA_VISIBLE_DEVICES=${GPUS[$i]} PORT=$((8000 + i)) bash "$ROOT/start_vllm_for_halo.sh" >"$log" 2>&1 &
    VLLM_PIDS+=($!)
done
work=$(mktemp -d "/tmp/grpo-$SLURM_JOB_ID-XXXXXX")
trap 'kill "${VLLM_PIDS[@]}" 2>/dev/null; wait "${VLLM_PIDS[@]}" 2>/dev/null; rm -rf "$work"' EXIT
for i in $(seq 0 $((VLLM_GPUS - 1))); do
    for _ in $(seq 180); do
        curl -sf "localhost:$((8000 + i))/health" >/dev/null && break
        kill -0 "${VLLM_PIDS[$i]}" 2>/dev/null || { echo "vLLM $i exited during startup; see its log" >&2; exit 1; }
        sleep 10
    done
    curl -sf "localhost:$((8000 + i))/health" >/dev/null || { echo "vLLM $i not healthy after 30 min" >&2; exit 1; }
done
echo "vLLM up at $(date +%T)"

# The sprite reward's judges are on OpenRouter: the key goes in through apptainer's environment, never a command line.
APPTAINERENV_OPENROUTER_API_KEY=$(set -a; [ -f "$MAIN/.env" ] && . "$MAIN/.env"; printf %s "${OPENROUTER_API_KEY:-}")
export APPTAINERENV_OPENROUTER_API_KEY
# DIST_NCCL_TIMEOUT_MINUTES must outlast episode_timeout (7200 s): ranks wait in a collective while a round rolls out.
apptainer exec --nv --contain --workdir "$work" --no-mount cwd --cleanenv \
    --env CUDA_VISIBLE_DEVICES="$TRAIN_GPUS" --env HALO_IN_CONTAINER=1 --env PYTHONNOUSERSITE=1 --env PYTHONPATH=/workspace \
    --env HF_HOME="$HF" --env HF_HUB_OFFLINE=1 --env WANDB_MODE=disabled \
    --env PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True --env DIST_NCCL_TIMEOUT_MINUTES=180 \
    --env NCCL_IB_DISABLE=1 --env NCCL_NET=Socket --env NCCL_P2P_LEVEL=NVL \
    --bind "$MAIN:/workspace" --bind "$RESULTS:$RESULTS" --bind "$HF:$HF" --bind /scratch1:/scratch1 --pwd /workspace \
    /fs/nexus-scratch/scheng03/containers/halo-hopper-1.3.0.sif \
    torchrun --nproc_per_node="$NPROC" --master_port=$((29500 + SLURM_JOB_ID % 1000)) \
    scripts/training/grpo/environmental.py "$CONFIG" ${EXTRA:-}
echo "grpo finished at $(date +%T)"
