#!/bin/bash
# One node, one model: vLLM (vllm image) in the background, then dungeon harness evals (Halo image) against it; the
# server stops when the job ends. EVALS lists the evals: stages separated by ';' run one after another, the evals in a
# stage (separated by ',') share the server at once, and each eval is PROMPT|RUN|MAX_TURNS|HINT[|HISTORY] (PROMPT may
# list several files or folders under prompts/prototyping, separated by spaces; HINT is agents, readme, guide or none, and
# left empty takes the environment's default, agents; HISTORY is run_harness.sh's REASONING_HISTORY, last or all).
# NUM_SAMPLES, TEMPERATURE, TOP_P and RUN_SUFFIX pass through to run_harness.sh when set. REPO runs another checkout's
# code (a worktree); results still go to halo-private/runs and prompts come from halo-private/prompts/prototyping.
#   mkdir -p ~/halo-competition/logs
#   MODEL=google/gemma-4-31B-it sbatch scripts/environments/dungeon/eval_vllm.sbatch          # easy, then snake
#   MODEL=Qwen/Qwen3.8-27B EVALS="medium|medium-none|40|none, medium|medium-guide|40|guide" \
#       sbatch scripts/environments/dungeon/eval_vllm.sbatch
# sbatch passes the submitting shell's environment, so these settings reach the job.
# qos high: medium caps a job at 8 CPUs and 64 GB.
#SBATCH --job-name=dungeon-eval
#SBATCH --account=csd-sarahwie
#SBATCH --partition=csd-h200-cml
#SBATCH --qos=high
#SBATCH --gres=gpu:h200-sxm:1
#SBATCH --cpus-per-task=16
#SBATCH --mem=128g
#SBATCH --time=12:00:00
#SBATCH --output=/nfshomes/scheng03/halo-competition/logs/%x-%j.out
set -uo pipefail

ROOT=/nfshomes/scheng03/halo-competition
MAIN=$ROOT/halo-private
REPO=${REPO:-$MAIN}
export MODEL=${MODEL:-meta-models/Muse-Glimmer-30B}
EVALS=${EVALS:-easy|easy|20|none; snake|snake|40|none}
MAX_WORKERS=${MAX_WORKERS:-24}            # concurrent episodes; each runs pytest on the job's CPUs
export PORT=$((8000 + SLURM_JOB_ID % 1000))  # two jobs on one node never share a port
VLLM_LOG=$ROOT/logs/vllm-$SLURM_JOB_ID.log

# Each model's highest reasoning level the harness can send: Qwen3.8's template rejects "high" and defaults to
# xhigh when sent none; Nemotron's hub template has no levels (thinking is on by default).
case "$MODEL" in
Qwen/Qwen3.8-27B | nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16) EFFORT=${EFFORT-} ;;
*) EFFORT=${EFFORT-high} ;;
esac

echo "node $(hostname)  gpu $CUDA_VISIBLE_DEVICES  port $PORT  model $MODEL  effort '${EFFORT}'"
echo "evals '$EVALS'  vllm log $VLLM_LOG"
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

# The model's commands run under Landlock (the dungeon environment's default sandbox; SANDBOX=local turns it off), which keeps them
# inside their episode's folder. The mounts are a second wall: the repo is read-only and only runs (where results
# go) is writable. --contain gives the eval its own empty home, /tmp and /var/tmp inside $work instead of the real home
# and the node's /tmp; --cleanenv keeps the submitting shell's variables (cache paths, tokens) out. datasets caches the
# prompt file under HF_HOME.
passthrough=()
for name in NUM_SAMPLES TEMPERATURE TOP_P; do
    [ -z "${!name:-}" ] || passthrough+=(--env "$name=${!name}")
done
[ -z "${RUN_SUFFIX+set}" ] || passthrough+=(--env "RUN_SUFFIX=$RUN_SUFFIX")
# A worktree's .git points into the main checkout's .git, and its untracked prompts live only in the main checkout.
repo_binds=()
[ "$REPO" = "$MAIN" ] || repo_binds=(--bind "$MAIN/.git:$MAIN/.git:ro" --bind "$MAIN/prompts:/workspace/prompts:ro")

harness() {  # PROMPT RUN MAX_TURNS HINT HISTORY
    echo "=== $2: $1 (max_turns $3, hint ${4:-default}, reasoning history ${5:-default}) from $(date +%T)"
    local work
    work=$(mktemp -d "/tmp/halo-eval-$SLURM_JOB_ID-XXXXXX") || return 1
    apptainer exec --contain --workdir "$work" --no-mount cwd --cleanenv \
        --env HALO_IN_CONTAINER=1 --env PYTHONNOUSERSITE=1 --env HF_HOME=/tmp/hf \
        --env PROMPT="$1" --env RUN="$2" --env MAX_TURNS="$3" --env HINT="$4" --env EFFORT="$EFFORT" \
        --env SANDBOX="${SANDBOX:-}" --env CARRY_REASONING="${CARRY_REASONING:-}" --env REASONING_HISTORY="$5" \
        "${passthrough[@]}" \
        --bind "$REPO:/workspace:ro" \
        --bind "$MAIN/runs:/workspace/runs" \
        "${repo_binds[@]}" \
        --pwd /workspace \
        /fs/nexus-scratch/scheng03/containers/halo-hopper-1.3.0.sif \
        bash scripts/environments/dungeon/run_harness.sh vllm "http://localhost:$PORT/v1" "$MODEL" --max_workers "$MAX_WORKERS" \
        >"$ROOT/logs/$SLURM_JOB_ID-$2.log" 2>&1
    local status=$?
    grep -h -E "overall:|wrote [0-9]+ episode" "$ROOT/logs/$SLURM_JOB_ID-$2.log" | sed "s/^/[$2] /"
    echo "=== $2 finished at $(date +%T) with exit $status"
    return $status
}

status=0
IFS=';' read -ra stages <<<"$EVALS"
for stage in "${stages[@]}"; do
    pids=()
    IFS=',' read -ra evals <<<"$stage"
    for spec in "${evals[@]}"; do
        IFS='|' read -r prompt run turns hint history <<<"$(echo "$spec" | xargs)"
        harness "$prompt" "$run" "$turns" "${hint:-}" "${history:-}" &
        pids+=($!)
    done
    for pid in "${pids[@]}"; do wait "$pid" || status=1; done
done
exit $status
