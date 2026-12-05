#!/bin/bash
# Run from Git Bash: `bash` in PowerShell is WSL, which has neither `python` nor `claude`.
set -euo pipefail
cd "$(dirname "$0")/../.."  # repo root, so the relative paths below resolve from anywhere
source game/.venv/Scripts/activate  # the game's python, for sandbox.py and the agent's pytest

# Keep the agent command on one line: sandbox.py runs it through cmd.exe, which stops at a newline.
# --restricted confines the file tools to the workspace and removes the shell tools,
# --tools adds Bash back, and --allowedTools lets it run pytest only.
# --permission-prompts none refuses anything that would ask for approval.
agent='claude --model opus -p --restricted --tools "Read,Edit,Write,Glob,Grep,Bash"'
agent+=' --allowedTools "Bash(python -m pytest *)"'
agent+=' --append-system-prompt "Shell access is limited: you may run the tests with python -m pytest (for example python -m pytest -q tests), and every other shell command is refused."'
agent+=' --output-format stream-json --verbose'
agent+=' --permission-mode acceptEdits --permission-prompts none < {prompt_file}'

python game/tools/sandbox.py run \
    --out-dir game/runs/snake-opus-v1 \
    --prompt-file game/prompts/snake.md \
    --agent "$agent"
