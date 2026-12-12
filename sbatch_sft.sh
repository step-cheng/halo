#!/bin/bash
# One 4-GPU H200 node: scripts/training/sft.py under torchrun in the Halo hopper image, on CONFIG. Checkpoints go where
# the config's output_dir says (scratch); the log to $RESULTS/logs.
#   sbatch sbatch_sft.sh
#   CONFIG=<config> EXTRA="--max_steps=2" sbatch sbatch_sft.sh       # a smoke run
# Settings (defaults in brackets): CONFIG [examples/sft/muse_glimmer/muse-glimmer-30b-dungeon-lora.yaml], EXTRA [CLI
# overrides for scalar fields], RESULTS [/fs/nexus-scratch/scheng03/halo-competition], HF_HOME [the shared HF cache].
#SBATCH --job-name=sft-glimmer
#SBATCH --account=csd-sarahwie
#SBATCH --partition=csd-h200-cml
#SBATCH --qos=huge-long
#SBATCH --gres=gpu:h200-sxm:4
#SBATCH --cpus-per-task=32
#SBATCH --mem=256g
#SBATCH --time=2-00:00:00
#SBATCH --output=/fs/nexus-scratch/scheng03/halo-competition/logs/%x-%j.out
set -euo pipefail

MAIN=/nfshomes/scheng03/halo-competition/halo-private
RESULTS=${RESULTS:-/fs/nexus-scratch/scheng03/halo-competition}
CONFIG=${CONFIG:-examples/sft/muse_glimmer/muse-glimmer-30b-dungeon-lora.yaml}
HF=${HF_HOME:-/fs/nexus-projects/cot_monitor/HF_HOME}
NPROC=$(echo "$CUDA_VISIBLE_DEVICES" | tr ',' '\n' | grep -c .)
work=$(mktemp -d "/tmp/sft-$SLURM_JOB_ID-XXXXXX")   # node-local: datasets workers leave .nfs files busy on NFS
trap 'rm -rf "$work"' EXIT
echo "node $(hostname)  gpus $CUDA_VISIBLE_DEVICES ($NPROC)  config $CONFIG  extra ${EXTRA:-}"
nvidia-smi --query-gpu=index,name,memory.used,memory.total --format=csv,noheader

SCRATCH1=$([ -d /scratch1 ] && echo 1)   # node-local merged models (sbatch_merge.sh) live there
apptainer exec --nv --cleanenv \
    --env PYTHONNOUSERSITE=1 --env PYTHONPATH=/workspace --env HF_HOME="$HF" --env HF_HUB_OFFLINE=1 \
    --env TMPDIR="$work" --env HALO_DATA_ROOT="$work" --env HF_DATASETS_CACHE="$work/datasets" \
    --env PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True --env WANDB_MODE=disabled \
    --bind "$MAIN:/workspace" --bind "$RESULTS:$RESULTS" --bind "$HF:$HF" ${SCRATCH1:+--bind /scratch1:/scratch1} --pwd /workspace \
    /fs/nexus-scratch/scheng03/containers/halo-hopper-1.3.0.sif \
    torchrun --nproc_per_node="$NPROC" --master_port=$((29500 + SLURM_JOB_ID % 1000)) \
    scripts/training/sft.py "$CONFIG" ${EXTRA:-}
echo "sft finished at $(date +%T)"
