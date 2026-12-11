#!/bin/bash
# Dungeon task rows against a hosted OpenAI-compatible endpoint (no GPU, no local server): eval_dungeon.py --tasks in
# the Halo image, graded by the task grader, one folder per episode under runs/<RUN>. The key is read from the repo's
# .env by name (KEY_VAR) and reaches the container as VLLM_API_KEY, the key Halo sends to a non-vendor URL.
#   python prompts/build_requests.py --tasks runs/<run>/tasks.jsonl     # in the image: pick the task rows
#   TASKS=runs/<run>/tasks.jsonl RUN=<run> sbatch scripts/environments/dungeon/eval_hosted.sbatch
# Settings (defaults in brackets): MODEL [meta-models/muse-spark-open], BASE_URL [Nebius Token Factory],
# KEY_VAR [NEBIUS_API_KEY], OUT [runs], MAX_TURNS [100], NUM_SAMPLES [2], TEMPERATURE [1.0], TOP_P [1.0], EFFORT [high],
# HINT [agents], REASONING_HISTORY [all], MAX_WORKERS [8], SAVE_PARTIAL [1: append each finished episode to
# <OUT>/<RUN>/trajectories.jsonl.partial, so a cancelled job keeps what was paid for; 0: off], MAX_RETRIES [8] and
# RETRY_BASE_WAIT [5 s]: a rate-limited turn waits about 5, 10, 20 ... s (jittered) instead of ending its episode,
# which a per-minute token limit (Baseten: 500k tokens/min) needs.
#SBATCH --job-name=dungeon-hosted
#SBATCH --account=csd-sarahwie
#SBATCH --partition=csd-h200-cml
#SBATCH --qos=high
#SBATCH --cpus-per-task=8
#SBATCH --mem=32g
#SBATCH --time=12:00:00
#SBATCH --output=/nfshomes/scheng03/halo-competition/logs/%x-%j.out
set -euo pipefail

ROOT=/nfshomes/scheng03/halo-competition
MAIN=$ROOT/halo-private
TASKS=${TASKS:?set TASKS to a task-row JSONL under runs/ or prompts/}
RUN=${RUN:?set RUN, the output folder under OUT}
OUT=${OUT:-runs}  # runs or eval: the repo folder results go to
MODEL=${MODEL:-meta-models/muse-spark-open}
BASE_URL=${BASE_URL:-https://api.tokenfactory.nebius.com/v1}
KEY_VAR=${KEY_VAR:-NEBIUS_API_KEY}

key=$(grep -E "^$KEY_VAR=" "$MAIN/.env" | head -1 | cut -d= -f2-)
[ -n "$key" ] || { echo "$KEY_VAR is empty in $MAIN/.env" >&2; exit 1; }
export APPTAINERENV_VLLM_API_KEY=$key  # passes --cleanenv without showing on the command line

env_kwargs=$(printf '{"hint": "%s", "reasoning_effort": "%s", "carry_reasoning": true, "reasoning_history": "%s"}' \
    "${HINT:-agents}" "${EFFORT:-high}" "${REASONING_HISTORY:-all}")
mkdir -p "$MAIN/$OUT"
[ ! -e "$MAIN/$OUT/$RUN" ] || { echo "$OUT/$RUN exists; pick another RUN" >&2; exit 1; }
echo "node $(hostname)  model $MODEL  tasks $TASKS  run $OUT/$RUN  env $env_kwargs"

# Landlock keeps the model's commands inside their episode folder; the read-only repo and writable runs/ are a
# second wall, as in eval_vllm.sbatch.
work=$(mktemp -d "/tmp/halo-hosted-$SLURM_JOB_ID-XXXXXX")
trap 'rm -rf "$work"' EXIT
apptainer exec --contain --workdir "$work" --no-mount cwd --cleanenv \
    --env HALO_IN_CONTAINER=1 --env PYTHONNOUSERSITE=1 --env HF_HOME=/tmp/hf --env PYTHONPATH=/workspace \
    --bind "$MAIN:/workspace:ro" --bind "$MAIN/$OUT:/workspace/$OUT" --pwd /workspace \
    /fs/nexus-scratch/scheng03/containers/halo-hopper-1.3.0.sif \
    python scripts/environments/dungeon/eval_dungeon.py --tasks "$TASKS" \
    --base_url "$BASE_URL" --model "$MODEL" --max_turns "${MAX_TURNS:-100}" --env_kwargs "$env_kwargs" \
    --temperature "${TEMPERATURE:-1.0}" --top_p "${TOP_P:-1.0}" --num_samples "${NUM_SAMPLES:-2}" \
    --save_reasoning $([ "${SAVE_PARTIAL:-1}" = 0 ] || echo --save_partial) --max_workers "${MAX_WORKERS:-8}" \
    --max_retries "${MAX_RETRIES:-8}" --retry_base_wait "${RETRY_BASE_WAIT:-5}" --patch_dir "$OUT/$RUN"
