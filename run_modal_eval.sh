#!/bin/bash
# Dungeon evals of GRPO LoRA checkpoints on Modal (scripts/environments/dungeon/modal_eval.py), sprite sheets and the
# metrics table on this cluster (CPU jobs on cml-scavenger only, away from the training job's GPUs).
#   bash run_modal_eval.sh deploy                 # snapshot this branch's HEAD and deploy the Modal app
#   bash run_modal_eval.sh probe                  # does the dungeon's Landlock sandbox work under gVisor?
#   STEPS="5 10 15" bash run_modal_eval.sh upload merge eval wait fetch render audit summarize
#   STEPS=5 SUFFIX=-smoke NUM_EXAMPLES=2 bash run_modal_eval.sh eval wait fetch
#   bash run_modal_eval.sh render-existing        # sprite sheets of the base and SFT runs' s0 episodes
# Steps run in the order given. Settings (defaults in brackets): STEPS [5 10 15], SUFFIX [none: a run-name suffix],
# MODELS [glimmer-30b-grpo-ck<step> per STEPS; glimmer-30b-base serves the Hub base], SEED [none: eval_dungeon.py
# --seed], NUM_EXAMPLES [0 = all 100], NUM_SAMPLES [1], ENV_KWARGS [none: JSON for eval_dungeon.py, e.g.
# '{"sandbox_backend": "local"}'], RESULTS [/fs/nexus-scratch/scheng03/halo-competition].
set -euo pipefail

HERE=$(cd "$(dirname "$0")" && pwd)
RESULTS=${RESULTS:-/fs/nexus-scratch/scheng03/halo-competition}
EVALS=$RESULTS/evals/dungeon-eval
GRPO=$RESULTS/checkpoints/grpo-muse-glimmer-30b-dungeon-lora-64
SFT=$RESULTS/checkpoints/sft-muse-glimmer-30b-dungeon-lora-v2/checkpoint-93
CONDA_PY=/fs/nexus-scratch/scheng03/miniconda3/envs/halo/bin
STEPS=${STEPS:-5 10 15}
SUFFIX=${SUFFIX:-}
BRANCH=$(git -C "$HERE" rev-parse --abbrev-ref HEAD)
export REPO_SNAPSHOT=${REPO_SNAPSHOT:-$RESULTS/tmp/modal-eval-snapshot}
MODAL_EVAL=("$CONDA_PY/python" "$HERE/scripts/environments/dungeon/modal_eval.py")
SCAVENGER=(sbatch --parsable --wait -p cml-scavenger -A cml-scavenger -q cml-scavenger --cpus-per-task=16 --mem=32g
    --time=04:00:00 --output="$RESULTS/logs/%x-%j.out")

names() { if [ -n "${MODELS:-}" ]; then echo $MODELS; else for s in $STEPS; do echo "glimmer-30b-grpo-ck$s"; done; fi; }
runs() { for n in $(names); do echo "$n$SUFFIX"; done; }

render() {  # RUN_DIR...: sprite sheets of sample 0, on a scavenger CPU node
    [ -e "$HERE/game/.venv" ] || ln -s "$(git -C "$HERE" worktree list | head -1 | cut -d' ' -f1)/game/.venv" "$HERE/game/.venv"
    "${SCAVENGER[@]}" --job-name=render-sprites --wrap \
        "cd '$HERE/judge' && '$CONDA_PY/python' render_eval_sprites.py --sample 0 --workers 16 $*"
}

for step in "$@"; do
    echo "=== $step ($(date +%T))"
    case "$step" in
    deploy)
        [ -z "$(git -C "$HERE" status --porcelain --untracked-files=no)" ] ||
            { echo "commit first: the jobs run the branch's HEAD, not the working tree" >&2; exit 1; }
        rm -rf "$REPO_SNAPSHOT"
        git clone -q --depth 1 --branch "$BRANCH" "file://$(git -C "$HERE" rev-parse --path-format=absolute --git-common-dir)" "$REPO_SNAPSHOT"
        echo "snapshot $(git -C "$REPO_SNAPSHOT" rev-parse --short HEAD) of $BRANCH"
        (cd "$HERE" && "$CONDA_PY/modal" deploy scripts/environments/dungeon/modal_eval.py) ;;
    probe) "${MODAL_EVAL[@]}" probe ;;
    upload)
        pairs=("glimmer-30b-sft-v2-ck93=$SFT")
        for s in $STEPS; do pairs+=("glimmer-30b-grpo-ck$s=$GRPO/checkpoint-$s"); done
        "${MODAL_EVAL[@]}" upload "${pairs[@]}" ;;
    merge) "${MODAL_EVAL[@]}" merge $(names) ;;
    eval)
        "${MODAL_EVAL[@]}" eval $(names) --results "$RESULTS" --suffix="$SUFFIX" \
            --num_samples "${NUM_SAMPLES:-1}" --num_examples "${NUM_EXAMPLES:-0}" --env_kwargs="${ENV_KWARGS:-}" ${SEED:+--seed "$SEED"} ;;
    wait) "${MODAL_EVAL[@]}" wait $(runs) --results "$RESULTS" ;;
    fetch) "${MODAL_EVAL[@]}" fetch $(runs) --dest "$EVALS" ;;
    render) render $(for run in $(runs); do echo "$EVALS/$run"; done) ;;
    render-existing) render "$EVALS/glimmer-30b-base" "$EVALS/glimmer-30b-sft-v2-ck93" ;;
    audit)
        "$CONDA_PY/python" "$HERE/scripts/environments/dungeon/audit_escapes.py" --sample 0 \
            $(for run in $(runs); do echo "$EVALS/$run"; done) | tee "$EVALS/audit-$(date +%H%M).txt" | grep '^==' ;;
    summarize)
        (cd "$HERE" && "$CONDA_PY/python" scripts/environments/dungeon/compare_runs.py \
            "$EVALS/glimmer-30b-base" "$EVALS/glimmer-30b-sft-v2-ck93" \
            $(for run in $(runs); do echo "$EVALS/$run"; done) --sample 0 --out "$EVALS/summary") ;;
    *) echo "unknown step $step" >&2; exit 1 ;;
    esac
done
