#!/bin/bash
# One Claude model through the dungeon harness on your Claude login (claude -p, no API key), CPU only. EVALS lists the
# evals as in eval_vllm.sbatch: stages separated by ';' run one after another, evals in a stage (separated by ',') run
# at once, each PROMPT|RUN|MAX_TURNS|HINT. Every prompt file runs its own claude process, 4 attempts in a row.
#   mkdir -p ~/halo-competition/logs
#   MODEL=haiku EVALS="medium|medium-agents-v2|40|agents" \
#       sbatch scripts/environments/dungeon/eval_claude.sbatch
# Results land in runs/<RUN>-<MODEL>-halo-v1/<prompt>/attempt-NNN (patch.diff, result.json, transcript.jsonl).
#SBATCH --job-name=dungeon-claude
#SBATCH --account=csd-sarahwie
#SBATCH --partition=csd-h200-cml
#SBATCH --qos=high
#SBATCH --cpus-per-task=16
#SBATCH --mem=64g
#SBATCH --time=12:00:00
#SBATCH --output=/nfshomes/scheng03/halo-competition/logs/%x-%j.out
set -uo pipefail

ROOT=/nfshomes/scheng03/halo-competition
MODEL=${MODEL:-haiku}
EVALS=${EVALS:-medium|medium-agents-v2|40|agents}
echo "node $(hostname)  model $MODEL  evals '$EVALS'"

# The model's commands run under Landlock, inside their episode's folder (the dungeon environment's default sandbox); the repo is
# read-only besides runs. Claude Code itself needs the real home: its login (~/.claude, ~/.claude.json) and the
# binary in ~/.local; it runs with no built-in tools, only the environment's. --contain keeps /tmp private to the eval.
harness() {  # PROMPT RUN MAX_TURNS HINT
    echo "=== $2: $1 (max_turns $3, hint ${4:-default}) from $(date +%T)"
    local work
    work=$(mktemp -d "/tmp/halo-claude-$SLURM_JOB_ID-XXXXXX") || return 1
    apptainer exec --contain --workdir "$work" --no-mount cwd --cleanenv \
        --env HALO_IN_CONTAINER=1 --env PYTHONNOUSERSITE=1 \
        --env PROMPT="$1" --env RUN="$2" --env MAX_TURNS="$3" --env HINT="$4" --env SANDBOX="${SANDBOX:-}" \
        --bind "$HOME" \
        --bind "$ROOT/halo-private:/workspace:ro" \
        --bind "$ROOT/halo-private/runs:/workspace/runs" \
        --pwd /workspace \
        /fs/nexus-scratch/scheng03/containers/halo-hopper-1.3.0.sif \
        bash scripts/environments/dungeon/run_harness.sh claude "$MODEL" \
        >"$ROOT/logs/$SLURM_JOB_ID-$2-$MODEL.log" 2>&1
    local status=$?
    grep -h -E "^\[[a-z0-9]+\] attempt" "$ROOT/logs/$SLURM_JOB_ID-$2-$MODEL.log" | sed "s/^/[$2] /"
    echo "=== $2 finished at $(date +%T) with exit $status"
    return $status
}

status=0
IFS=';' read -ra stages <<<"$EVALS"
for stage in "${stages[@]}"; do
    pids=()
    IFS=',' read -ra evals <<<"$stage"
    for spec in "${evals[@]}"; do
        IFS='|' read -r prompt run turns hint <<<"$(echo "$spec" | xargs)"
        harness "$prompt" "$run" "$turns" "${hint:-}" &
        pids+=($!)
    done
    for pid in "${pids[@]}"; do wait "$pid" || status=1; done
done
exit $status
