#!/bin/bash
# HF Jobs body of the trainer job (hf_grpo_launch.sh): the code snapshot as a one-commit git repo (the dungeon
# environment reads game/ at HEAD), the recipe's server list cut to VLLM_GPUS servers and waited for, then environment
# GRPO on the TRAIN_GPUS GPUs.
# Resumes OUT's last complete checkpoint when it has one.
set -euo pipefail
mkdir -p /tmp/r && tar xzf "/outputs/$CODE" -C /tmp/r && cd /tmp/r
git init -q && git add -A && git -c user.name=run -c user.email=run@localhost commit -qm snapshot
export PYTHONPATH=/tmp/r PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True DIST_NCCL_TIMEOUT_MINUTES=180
python3 - <<'EOF'
import os, time, urllib.request
import yaml
n = int(os.environ["VLLM_GPUS"])
path = os.environ["CONFIG"]
cfg = yaml.safe_load(open(path))
cfg["rollout_server_configs"] = cfg["rollout_server_configs"][:n]
yaml.safe_dump(cfg, open(path, "w"), sort_keys=False)
deadline = time.time() + 3600
for port in range(8000, 8000 + n):
    while True:
        try:
            urllib.request.urlopen(f"http://vllm:{port}/health", timeout=10)
            print("vllm", port, "up", flush=True)
            break
        except Exception:
            if time.time() > deadline:
                raise SystemExit(f"vllm:{port} not up after an hour")
            time.sleep(20)
EOF
RESUME=$(ls -d "$OUT"/checkpoint-*/ 2>/dev/null | sort -t- -k2 -n | tail -1 || true)
echo "output $OUT  resume ${RESUME:-none}"
torchrun --nproc_per_node="$TRAIN_GPUS" scripts/training/grpo/environmental.py "$CONFIG" --output_dir="$OUT" \
    ${RESUME:+--resume_from_checkpoint=true} ${EXTRA:-}
