#!/bin/bash
# Copy the small summaries of the results on scratch into the repo's results/ folder, in the same layout, for git: each
# run's analysis.txt and accepted.jsonl, the attempt tables and the SFT datasets. Trajectories and patches stay on
# scratch. RESULTS [/fs/nexus-scratch/scheng03/halo-competition]
set -euo pipefail
RESULTS=${RESULTS:-/fs/nexus-scratch/scheng03/halo-competition}
REPO=$(cd "$(dirname "$0")/../../.." && pwd)
rsync -a --prune-empty-dirs \
    --include='*/' --include='analysis.txt' --include='accepted.jsonl' --include='attempts.jsonl' \
    --include='datasets/**' --exclude='logs/***' --exclude='*' \
    "$RESULTS/" "$REPO/results/"
echo "synced summaries from $RESULTS into $REPO/results ($(du -sh "$REPO/results" | cut -f1))"
