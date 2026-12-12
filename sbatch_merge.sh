#!/bin/bash
# Fold a PEFT adapter into its base model (merge_peft_adapters.py --streaming: shard by shard, the base's dtype and
# key spelling) on cml35, writing to OUT on the node's local disk by default (NFS scratch is too full for 60 GB).
#   ADAPTER=<adapter dir> OUT=/scratch1/scheng03/<name> sbatch sbatch_merge.sh
#SBATCH --job-name=merge-lora
#SBATCH --account=csd-sarahwie
#SBATCH --partition=csd-h200-cml
#SBATCH --nodelist=cml35
#SBATCH --qos=high
#SBATCH --cpus-per-task=8
#SBATCH --mem=64g
#SBATCH --time=04:00:00
#SBATCH --output=/fs/nexus-scratch/scheng03/halo-competition/logs/%x-%j.out
set -euo pipefail

MAIN=/nfshomes/scheng03/halo-competition/halo-private
RESULTS=/fs/nexus-scratch/scheng03/halo-competition
HF=/fs/nexus-projects/cot_monitor/HF_HOME
ADAPTER=${ADAPTER:?set ADAPTER to a PEFT adapter folder}
OUT=${OUT:?set OUT to the merged model folder}
mkdir -p "$(dirname "$OUT")"
[ ! -e "$OUT" ] || { echo "$OUT exists" >&2; exit 1; }
df -h "$(dirname "$OUT")" | tail -1
echo "merge $ADAPTER -> $OUT on $(hostname) at $(date +%T)"

apptainer exec --cleanenv \
    --env PYTHONNOUSERSITE=1 --env PYTHONPATH=/workspace --env HF_HOME="$HF" --env HF_HUB_OFFLINE=1 \
    --bind "$MAIN:/workspace" --bind "$RESULTS:$RESULTS" --bind "$HF:$HF" --bind "$(dirname "$OUT"):$(dirname "$OUT")" \
    --pwd /workspace /fs/nexus-scratch/scheng03/containers/halo-hopper-1.3.0.sif \
    python scripts/after_training/merge_peft_adapters.py --adapter_dir "$ADAPTER" --output_dir "$OUT" --streaming \
        --base_revision 1297fd7dfeac4598948a5d15886968435c81c2b7
du -sh "$OUT"; ls "$OUT" | head -20
echo "merge finished at $(date +%T)"
