#!/bin/bash
# One node: vLLM serves the model (vllm image, in the background), then eval_dungeon.py --tasks (Halo image) grades the
# task rows under a training config, so sampling, turns and environment settings are the run's own. Results go to
# $RESULTS/<OUT>/<RUN> (scratch, outside the repo): trajectories.jsonl, results.json and one <id>-s<sample> folder per episode (patch.diff, result.json).
#   sbatch sbatch_eval.sh
#   RUN=glimmer-30b-smoke NUM_EXAMPLES=2 NUM_SAMPLES=1 sbatch sbatch_eval.sh
#   TASKS=prompts/sft_spark_prompts.jsonl NUM_SAMPLES=4 OUT=rollouts/glimmer RUN=glimmer-rs-v1 sbatch sbatch_eval.sh
# Settings (defaults in brackets): MODEL [meta-models/Muse-Glimmer-30B],
# CONFIG [examples/grpo/environmental/muse_glimmer/vllm/muse-glimmer-30b-dungeon.yaml], TASKS [prompts/eval.jsonl],
# RESULTS [/fs/nexus-scratch/scheng03/halo-competition], OUT [evals/dungeon-eval], RUN [glimmer-30b-base], NUM_EXAMPLES [0 = all], NUM_SAMPLES [8],
# LORA [none: a PEFT adapter folder, served beside the base and evaluated in its place], SEED [none: --seed, every request seeded], MAX_WORKERS [32], SAVE_PARTIAL [1: append each finished episode to <OUT>/<RUN>/trajectories.jsonl.partial, so a
# cancelled or timed-out job keeps them; 0: off]. vLLM runs one data-parallel engine copy per GPU of the job.
# qos huge-long allows 32 CPUs, 256 GB and 10 days a job; each episode runs the game's tests and probes on the CPUs,
# which is what bounds throughput, not the GPUs.
#SBATCH --job-name=dungeon-eval-glimmer
#SBATCH --account=csd-sarahwie
#SBATCH --partition=csd-h200-cml
#SBATCH --qos=huge-long
#SBATCH --gres=gpu:h200-sxm:2
#SBATCH --cpus-per-task=32
#SBATCH --mem=256g
#SBATCH --time=3-00:00:00
#SBATCH --output=/fs/nexus-scratch/scheng03/halo-competition/logs/%x-%j.out
set -euo pipefail

ROOT=/nfshomes/scheng03/halo-competition
MAIN=$ROOT/halo-private
export MODEL=${MODEL:-meta-models/Muse-Glimmer-30B}
CONFIG=${CONFIG:-examples/grpo/environmental/muse_glimmer/vllm/muse-glimmer-30b-dungeon.yaml}
RESULTS=${RESULTS:-/fs/nexus-scratch/scheng03/halo-competition}  # seen as /results in the container
TASKS=${TASKS:-prompts/eval.jsonl}
TASKS=${TASKS/#$RESULTS//results}
RUN=${RUN:-glimmer-30b-base}
OUT=${OUT:-evals/dungeon-eval}
export LORA=${LORA:-} LORA_NAME=${LORA_NAME:-lora}
SERVED=${LORA:+$LORA_NAME}; SERVED=${SERVED:-$MODEL}
export DP=$(echo "$CUDA_VISIBLE_DEVICES" | tr ',' '\n' | grep -c .)
export PORT=$((8000 + SLURM_JOB_ID % 1000))  # two jobs on one node never share a port
VLLM_LOG=$RESULTS/logs/vllm-$SLURM_JOB_ID.log

mkdir -p "$RESULTS/$OUT"
[ ! -e "$RESULTS/$OUT/$RUN" ] || { echo "$OUT/$RUN exists; pick another RUN" >&2; exit 1; }
echo "node $(hostname)  gpu $CUDA_VISIBLE_DEVICES (dp $DP)  port $PORT  model $MODEL  lora ${LORA:-none}  config $CONFIG  tasks $TASKS  out $OUT/$RUN"
echo "vllm log $VLLM_LOG"
bash "$ROOT/start_vllm_for_halo.sh" >"$VLLM_LOG" 2>&1 &
VLLM_PID=$!
trap 'kill $VLLM_PID 2>/dev/null; wait $VLLM_PID 2>/dev/null' EXIT

# Loading the weights and capturing CUDA graphs takes minutes; give up after 30.
for _ in $(seq 180); do
    curl -sf "localhost:$PORT/health" >/dev/null && break
    kill -0 $VLLM_PID 2>/dev/null || { echo "vLLM exited during startup; see $VLLM_LOG" >&2; exit 1; }
    sleep 10
done
curl -sf "localhost:$PORT/health" >/dev/null || { echo "vLLM not healthy after 30 min; see $VLLM_LOG" >&2; exit 1; }
echo "vLLM up at $(date +%T)"

# Landlock keeps the model's commands inside their episode folder; the read-only repo is a second wall. --contain gives the eval its own home and /tmp inside $work; --cleanenv keeps this shell's variables out.
work=$(mktemp -d "/tmp/halo-eval-$SLURM_JOB_ID-XXXXXX")
trap 'kill $VLLM_PID 2>/dev/null; wait $VLLM_PID 2>/dev/null; rm -rf "$work"' EXIT
apptainer exec --contain --workdir "$work" --no-mount cwd --cleanenv \
    --env HALO_IN_CONTAINER=1 --env PYTHONNOUSERSITE=1 --env HF_HOME=/tmp/hf --env PYTHONPATH=/workspace \
    --bind "$MAIN:/workspace:ro" --bind "$RESULTS:/results" --pwd /workspace \
    /fs/nexus-scratch/scheng03/containers/halo-hopper-1.3.0.sif \
    python scripts/environments/dungeon/eval_dungeon.py --training_config "$CONFIG" --tasks "$TASKS" \
    --base_url "http://localhost:$PORT/v1" --model "$SERVED" \
    --num_examples "${NUM_EXAMPLES:-0}" --num_samples "${NUM_SAMPLES:-8}" --max_workers "${MAX_WORKERS:-32}" ${SEED:+--seed "$SEED"} \
    --save_reasoning $([ "${SAVE_PARTIAL:-1}" = 0 ] || echo --save_partial) --output_path "/results/$OUT/$RUN/results.json" --patch_dir "/results/$OUT/$RUN"
echo "eval finished at $(date +%T)"
