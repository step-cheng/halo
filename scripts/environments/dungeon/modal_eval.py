"""Dungeon evals of merged LoRA checkpoints on Modal: adapters in, merged models and eval runs on one Volume.

The Volume ``halo-dungeon-eval`` holds ``adapters/<name>``, ``models/<name>`` (merged), ``hf/`` (the Hub cache) and
``runs/<run>`` (what ``eval_dungeon.py --patch_dir`` writes). An eval serves a merged model with vLLM on 2 H200s and
runs the harness, in the Halo image, on CPUs against it through a tunnel. The code the jobs run is a shallow clone of
one branch of this repo (``REPO_SNAPSHOT``), baked into the image in place of its Halo, so the game commit recorded matches a local one.
    REPO_SNAPSHOT=<clone> modal deploy scripts/environments/dungeon/modal_eval.py
    python scripts/environments/dungeon/modal_eval.py upload|probe|merge|eval|wait|fetch ...   (see run_modal_eval.sh)
"""

import argparse
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

import modal

APP_NAME = "halo-dungeon-eval"
VOLUME_NAME = "halo-dungeon-eval"
VOL = Path("/vol")
REPO = Path("/workspace")  # where the image installs Halo (editable): the snapshot replaces its tree
BASE_MODEL = "meta-models/Muse-Glimmer-30B"
BASE_NAME = "glimmer-30b-base"  # the model name that serves BASE_MODEL from the Hub cache, not models/<name>
BASE_REVISION = "1297fd7dfeac4598948a5d15886968435c81c2b7"  # the revision every local merge and eval used
SFT_ADAPTER = "glimmer-30b-sft-v2-ck93"  # the GRPO run's starting point, folded into the base
EVAL_CONFIG = "examples/grpo/environmental/muse_glimmer/vllm/muse-glimmer-30b-dungeon.yaml"
CHAT_TEMPLATE = "jinja-templates/muse-glimmer/muse-glimmer-reasoning-effort.jinja"
TEMPLATE_PATH = "/templates/muse-glimmer-reasoning-effort.jinja"
TASKS = "prompts/eval.jsonl"
VLLM_PORT = 8000
ADAPTER_FILES = ("adapter_config.json", "adapter_model.safetensors", "chat_template.jinja", "tokenizer.json",
                 "tokenizer_config.json", "processor_config.json")  # fmt: skip
COMMIT_EVERY_S = 300

app = modal.App(APP_NAME)
volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True, version=2)


def _halo_image() -> modal.Image:
    image = (
        modal.Image.from_registry("public.ecr.aws/whitecircle/halo:hopper-1.3.0")
        .entrypoint([])
        .run_commands(f"rm -rf {REPO} && mkdir {REPO}")
        .env({"PYTHONPATH": str(REPO), "HALO_IN_CONTAINER": "1", "PYTHONNOUSERSITE": "1", "HF_HOME": str(VOL / "hf")})
    )
    if modal.is_local():
        snapshot = os.environ.get("REPO_SNAPSHOT")
        if not snapshot:
            raise SystemExit("set REPO_SNAPSHOT to a clone of the branch the jobs run (run_modal_eval.sh makes one)")
        image = image.add_local_dir(snapshot, str(REPO), copy=True)
    return image


halo_image = _halo_image()


def _vllm_image() -> modal.Image:
    # Modal's own client in the image's packages: the image's PYTHONPATH sitecustomize (Halo's vLLM patches) runs
    # instead of Modal's (human-docs/modal.md, Serving with vLLM).
    image = (
        modal.Image.from_registry("public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0")
        .entrypoint([])
        .run_commands(
            "ln -sf /usr/bin/python3 /usr/local/bin/python",  # Modal finds the image's Python as `python`
            f"python3 -m pip install --no-cache-dir 'modal=={modal.__version__}'",
        )
        .env({"VLLM_SERVER_DEV_MODE": "0"})  # no weight-sync routes on a tunnelled server
    )
    if modal.is_local():
        image = image.add_local_file(Path(__file__).resolve().parents[3] / CHAT_TEMPLATE, TEMPLATE_PATH, copy=True)
    return image


vllm_image = _vllm_image()

with halo_image.imports():  # Halo exists only in the image
    from halo.environments.tasks.dungeon import landlock_exec, pydeps
    from halo.environments.tasks.dungeon.environment import DungeonLocalSandbox, LandlockSandbox
    from halo.environments.tasks.dungeon.grading import has_pygame, run_tests
    from halo.environments.tasks.dungeon.workspace import load_game


def _healthy() -> bool:
    try:
        with urllib.request.urlopen(f"http://localhost:{VLLM_PORT}/health", timeout=5) as r:
            return r.status == 200
    except OSError:
        return False


def _committer(stop: threading.Event) -> None:
    while not stop.wait(COMMIT_EVERY_S):
        volume.commit()


@app.function(image=halo_image, cpu=4, memory=8192, timeout=1800)
def probe_sandbox() -> dict:
    """Whether the dungeon environment's Landlock sandbox works under Modal's gVisor, as on the cluster: the kernel's
    Landlock ABI, then a confined program's reads, writes and connects outside its folder (each must fail) and the
    game's own tests inside it (must pass)."""
    report = {"landlock_abi": landlock_exec.abi_version(), "required_abi": landlock_exec.REQUIRED_ABI}
    escapes = {
        "read_repo": f"head -c 20 {REPO}/AGENTS.md",
        "write_outside": "echo x > /root/escape && cat /root/escape",
        "connect_tcp": "python3 -c \"import socket; socket.create_connection(('1.1.1.1', 80), 5); print('connected')\"",
    }
    game_files, commit = load_game("HEAD")
    for name, cls in (("landlock", LandlockSandbox), ("local", DungeonLocalSandbox)):
        try:
            sandbox = cls()
        except RuntimeError as err:
            report[name] = {"available": False, "error": str(err)}
            continue
        result = {"available": True}
        for key, command in escapes.items():
            r = sandbox.run(command, language="bash", timeout=30)
            result[key] = "blocked" if r.returncode != 0 or not r.stdout.strip() else f"ALLOWED: {r.stdout.strip()}"
        site = (pydeps.site_packages(sandbox.pydeps),) if sandbox.pydeps else ()
        with sandbox.open_session() as session:
            for path, content in game_files.items():
                session.write_file(path, content)
            pygame = has_pygame(session, site)
            result["pygame"] = pygame
            result["game_tests"] = run_tests(session, secrets.token_hex(8), pygame, site)
        report[name] = result
    report["game_commit"] = commit
    return report


@app.function(image=halo_image, cpu=8, memory=65536, timeout=3 * 3600, volumes={str(VOL): volume})
def merge(adapter: str, base: str, out: str) -> str:
    """Folds ``adapters/<adapter>`` into ``base`` (a Hub id at ``BASE_REVISION``, or a merged model on the Volume)
    as ``models/<out>``, shard by shard; returns the output folder. A finished output is left as it is."""
    target = VOL / "models" / out
    if (target / "config.json").is_file():
        return str(target)
    with tempfile.TemporaryDirectory() as tmp:
        staged = Path(tmp) / adapter
        shutil.copytree(VOL / "adapters" / adapter, staged)
        config = json.loads((staged / "adapter_config.json").read_text())
        config["base_model_name_or_path"] = base if base == BASE_MODEL else str(VOL / "models" / base)
        (staged / "adapter_config.json").write_text(json.dumps(config, indent=2))
        command = [sys.executable, "scripts/after_training/merge_peft_adapters.py", "--adapter_dir", str(staged),
                   "--output_dir", str(target), "--streaming"]  # fmt: skip
        if base == BASE_MODEL:
            command += ["--base_revision", BASE_REVISION]
        subprocess.run(command, cwd=REPO, check=True)
    volume.commit()
    return str(target)


@app.function(image=halo_image, cpu=32, memory=131072, timeout=6 * 3600, volumes={str(VOL): volume})
def harness(base_url: str, api_key: str, model: str, run: str, num_samples: int, num_examples: int,
            env_kwargs: str, seed: int | None) -> int:  # fmt: skip
    """``eval_dungeon.py`` over the eval tasks against ``base_url``, under the eval contract's config, into
    ``runs/<run>``; returns its exit code."""
    out = VOL / "runs" / run
    out.mkdir(parents=True, exist_ok=True)
    command = [sys.executable, "scripts/environments/dungeon/eval_dungeon.py", "--training_config", EVAL_CONFIG,
               "--tasks", TASKS, "--base_url", f"{base_url}/v1", "--model", model,
               "--num_examples", str(num_examples), "--num_samples", str(num_samples), "--max_workers", "32",
               "--save_reasoning", "--save_partial", "--output_path", str(out / "results.json"),
               "--patch_dir", str(out)]  # fmt: skip
    if env_kwargs:
        command += ["--env_kwargs", env_kwargs]
    if seed is not None:
        command += ["--seed", str(seed)]
    stop = threading.Event()
    threading.Thread(target=_committer, args=(stop,), daemon=True).start()
    env = {**os.environ, "VLLM_API_KEY": api_key, "HF_HOME": "/tmp/hf"}
    with (out / "harness.log").open("w") as log:
        code = subprocess.run(command, cwd=REPO, env=env, stdout=log, stderr=subprocess.STDOUT).returncode
    stop.set()
    volume.commit()
    return code


@app.function(image=vllm_image, gpu="H200:2", cpu=8, memory=65536, timeout=7 * 3600, volumes={str(VOL): volume})
def serve_and_eval(
    model: str, run: str, num_samples: int = 1, num_examples: int = 0, env_kwargs: str = "", seed: int | None = None
) -> int:
    """Serves ``models/<model>`` as ``start_vllm_for_halo.sh`` does (one engine copy per GPU) and runs ``harness``
    against it through a tunnel; returns the harness's exit code."""
    api_key = secrets.token_urlsafe(24)
    source = [BASE_MODEL, "--revision", BASE_REVISION] if model == BASE_NAME else [str(VOL / "models" / model)]
    log = VOL / "runs" / f"{run}.vllm.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    server = subprocess.Popen(
        ["vllm", "serve", *source, "--port", str(VLLM_PORT), "--served-model-name", model,
         "--api-key", api_key, "--max-model-len", "131072", "--data-parallel-size", "2", "--moe-backend", "triton",
         "--return-tokens-as-token-ids", "--logprobs-mode", "processed_logprobs", "--enable-prefix-caching",
         "--enable-auto-tool-choice", "--tool-call-parser", "muse_glimmer", "--reasoning-parser", "muse_glimmer",
         "--chat-template", TEMPLATE_PATH],
        stdout=log.open("w"), stderr=subprocess.STDOUT, env={**os.environ, "HF_HOME": str(VOL / "hf")},
    )  # fmt: skip
    try:
        deadline = time.monotonic() + 1800
        while not _healthy():
            if server.poll() is not None or time.monotonic() > deadline:
                volume.commit()
                raise RuntimeError(f"vLLM did not come up; see runs/{log.name} on the Volume")
            time.sleep(10)
        with modal.forward(VLLM_PORT) as tunnel:
            return harness.remote(tunnel.url, api_key, model, run, num_samples, num_examples, env_kwargs, seed)
    finally:
        server.terminate()
        server.wait(60)
        volume.commit()


# ----------------------------------------------------------------------------------------------- local commands
def _calls_file(results: Path) -> Path:
    return results / "evals" / "modal-calls.json"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("upload", help="put adapter folders on the Volume as adapters/<name>")
    p.add_argument("pairs", nargs="+", help="NAME=ADAPTER_DIR")
    sub.add_parser("probe", help="check the dungeon sandbox under gVisor")
    p = sub.add_parser("merge", help="merge the SFT adapter into the base, then each named adapter on top")
    p.add_argument("names", nargs="+")
    p = sub.add_parser("fetch", help="download runs/<run> and its vLLM log into DEST/<run>")
    p.add_argument("names", nargs="+")
    p.add_argument("--dest", type=Path, required=True)
    for name in ("eval", "wait"):
        p = sub.add_parser(name)
        p.add_argument("names", nargs="+", help="merged model names (eval) or run names (wait)")
        p.add_argument("--results", type=Path, required=True, help="where modal-calls.json is kept")
        if name == "eval":
            p.add_argument("--num_samples", type=int, default=1)
            p.add_argument("--num_examples", type=int, default=0)
            p.add_argument("--env_kwargs", default="", help="JSON passed to eval_dungeon.py, e.g. a sandbox_backend")
            p.add_argument("--suffix", default="", help="appended to the run name, e.g. -smoke")
            p.add_argument("--seed", type=int, default=None, help="eval_dungeon.py --seed: every request seeded")
    args = parser.parse_args()

    if args.command == "upload":
        with volume.batch_upload(force=True) as batch:
            for pair in args.pairs:
                name, folder = pair.split("=", 1)
                for file in ADAPTER_FILES:
                    if (Path(folder) / file).is_file():
                        batch.put_file(Path(folder) / file, f"/adapters/{name}/{file}")
                print(f"uploaded {folder} as adapters/{name}")
        return
    deployed = modal.Function.from_name
    if args.command == "probe":
        print(json.dumps(deployed(APP_NAME, "probe_sandbox").remote(), indent=1))
    elif args.command == "merge":
        fn = deployed(APP_NAME, "merge")
        sft = f"{SFT_ADAPTER}-merged"
        print(fn.remote(SFT_ADAPTER, BASE_MODEL, sft))
        for out in fn.starmap([(name, sft, name) for name in args.names]):
            print(out)
    elif args.command == "eval":
        calls_file = _calls_file(args.results)
        calls = json.loads(calls_file.read_text()) if calls_file.exists() else {}
        fn = deployed(APP_NAME, "serve_and_eval")
        for name in args.names:
            run = name + args.suffix
            call = fn.spawn(name, run, args.num_samples, args.num_examples, args.env_kwargs, args.seed)
            calls[run] = call.object_id
            print(f"{run}: spawned {call.object_id}")
        calls_file.parent.mkdir(parents=True, exist_ok=True)
        calls_file.write_text(json.dumps(calls, indent=1) + "\n")
    elif args.command == "fetch":
        for run in args.names:
            target = args.dest / run
            if target.exists():
                sys.exit(f"{target} exists; move it away first")
            count = 0
            for entry in volume.listdir(f"/runs/{run}", recursive=True):
                if entry.type != modal.volume.FileEntryType.FILE:
                    continue
                local = target / Path(entry.path.lstrip("/")).relative_to(f"runs/{run}")
                local.parent.mkdir(parents=True, exist_ok=True)
                with local.open("wb") as f:
                    for chunk in volume.read_file(entry.path):
                        f.write(chunk)
                count += 1
            with (target / "vllm.log").open("wb") as f:
                for chunk in volume.read_file(f"/runs/{run}.vllm.log"):
                    f.write(chunk)
            print(f"{run}: {count} files -> {target}")
    elif args.command == "wait":
        calls = json.loads(_calls_file(args.results).read_text())
        failed = False
        for run in args.names:
            code = modal.FunctionCall.from_id(calls[run]).get()
            print(f"{run}: harness exit {code}")
            failed |= code != 0
        sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
