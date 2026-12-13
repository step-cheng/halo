#!/bin/bash
# HF Jobs body of the vLLM job (hf_grpo_launch.sh): VLLM_GPUS servers of the merged SFT policy, one per GPU, on ports
# 8000 up, with the flags start_vllm_for_halo.sh gives Glimmer. Exits when any server does.
set -euo pipefail
MODEL=halo-comp-umd/glimmer-30b-sft-v2-merged
mkdir -p /tmp/r && tar xzf "/outputs/$CODE" -C /tmp/r jinja-templates
python3 -c "from huggingface_hub import snapshot_download as s; print(s('$MODEL'))"   # once, before the servers read it
export VLLM_SERVER_DEV_MODE=1 HF_HUB_OFFLINE=1
for i in $(seq 0 $((VLLM_GPUS - 1))); do
    CUDA_VISIBLE_DEVICES=$i vllm serve "$MODEL" --port $((8000 + i)) --max-model-len 131072 \
        --weight-transfer-config '{"backend": "nccl"}' --moe-backend triton \
        --return-tokens-as-token-ids --logprobs-mode processed_logprobs \
        --enable-prefix-caching --enable-auto-tool-choice \
        --tool-call-parser muse_glimmer --reasoning-parser muse_glimmer \
        --chat-template /tmp/r/jinja-templates/muse-glimmer/muse-glimmer-reasoning-effort.jinja \
        > >(sed -u "s/^/[vllm$i] /") 2>&1 &
done
wait -n
echo "a vLLM server exited" >&2
exit 1
