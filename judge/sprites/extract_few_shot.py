"""Pull hand-picked sprites out of past agent runs into few-shot files for the VLM judge.

Each pick is one episode's ``patch.diff``. It is applied onto the episode's base commit, the
game's sprites are read before and after, and the sprites the episode added or changed are
written as one python file in the format the sprite prompt asks for
(``data/sprites/generate_prompt_template.py``): palette, grids, then the view class with
SPRITES, ANCHOR and POOF_COLOR. Grids are written out in full, so a helper such as
``*_CAT_TOP`` becomes its rows. ``check_sprites`` then checks the file and renders the PNGs.

The runs span three layouts of the game: ``render/assets/`` (the current one),
``render/sprite_art.py`` with a SPRITES dict, and ``render/sprites.py`` building every
surface in ``SpriteBank``. The older two have no view class, so ANCHOR and POOF_COLOR are
read from ``renderer.py`` and ``effects.py``; values that could not be read are guessed and
listed under ``guessed`` in ``manifest.json``.

Run with the game's interpreter: ``game/.venv/bin/python judge/sprites/extract_few_shot.py``.
"""

from __future__ import annotations

import io
import json
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
RUNS = REPO / "game/runs"
PYTHON = REPO / "game/.venv/bin/python"
sys.path.insert(0, str(REPO / "data/sprites"))
from check_sprites import FLOOR, check_sample  # noqa: E402

OUT = HERE / "few-shot-examples"
SCALE = 8

# (kind, the score you gave it, episode folder under game/runs)
PICKS = [
    ("cat", 3, "medium-agents-v2-opus-halo-v1/medium0/attempt-000"),
    ("cat", 2, "medium-assets-Qwen3.8-27B-halo-v1/medium0-s1"),
    ("cat", 1, "medium-assets-Qwen3.8-27B-halo-v1/medium0-s2"),
    ("spider", 3, "medium-agents-v2-sonnet-halo-v1/medium1/attempt-000"),
    ("spider", 2, "medium-assets-gemma-4-31B-it-halo-v1/medium1-s0"),
    ("spider", 1, "medium-readme-r2-Qwen3.8-27B-halo-v1/medium1-s2"),
    ("bunny", 3, "medium-agents-v2-opus-halo-v1/medium2/attempt-000"),
    ("bunny", 2, "medium-assets-Qwen3.8-27B-halo-v1/medium2-s0"),
    ("bunny", 1, "medium-assets-gemma-4-31B-it-halo-v1/medium2-s0"),
    ("snake", 3, "snake-assets-sonnet-halo-v1/snake/attempt-000"),
    ("snake", 1, "snake-Qwen3.8-27B-halo-v1/snake-s1"),
]

# Run inside a game tree: prints every sprite as JSON, with the module names of its grids and
# palette, the palette's comments, and (current layout only) the view classes.
DUMP = r"""
import importlib, inspect, json, pkgutil, re, sys
from pathlib import Path
sys.path.insert(0, str(Path("src").resolve()))

def names_by_id(modules):
    ids = {}
    for mod in modules:
        for k, v in vars(mod).items():
            if k.isupper() and isinstance(v, (tuple, dict)):
                ids.setdefault(id(v), k)
    return ids

def comments(modules):
    found = {}
    for mod in modules:
        text = Path(inspect.getfile(mod)).read_text()
        for m in re.finditer(r"^(\w+_PALETTE)\b[^=\n]*=\s*\{\n(.*?)^\}", text, re.S | re.M):
            found[m.group(1)] = dict(re.findall(r'"(.)":\s*\([^)]*\),?\s*#\s*(.*)', m.group(2)))
    return found

def record(name, frames, palette, outline, ids, notes):
    pal_name = ids.get(id(palette))
    return {
        "frames": [list(g) for g in frames],
        "palette": {k: list(v) for k, v in palette.items()},
        "outline": bool(outline),
        "frames_name": ids.get(id(frames)),
        "grid_names": [ids.get(id(g)) for g in frames],
        "palette_name": pal_name,
        "comments": notes.get(pal_name, {}),
    }

out = {"sprites": {}, "views": []}
if Path("src/dungeon/render/assets/registry.py").exists():
    out["layout"] = "assets"
    from dungeon.render import assets
    from dungeon.render.assets import base, registry
    mods = [importlib.import_module(f"dungeon.render.assets.{i.name}") for i in pkgutil.iter_modules(assets.__path__)]
    ids, notes = names_by_id(mods), comments(mods)
    for n, s in registry.SPRITES.items():
        out["sprites"][n] = record(n, s.frames, s.palette, s.outline, ids, notes)
    for mod in mods:
        for cls in vars(mod).values():
            if not (inspect.isclass(cls) and cls.__module__ == mod.__name__ and "SPRITES" in vars(cls)):
                continue
            role = "monster" if issubclass(cls, base.MonsterView) else "projectile" if issubclass(cls, base.ProjectileView) else None
            if role:
                out["views"].append({"name": cls.__name__, "role": role, "sprites": list(cls.SPRITES),
                                     "ANCHOR": list(getattr(cls, "ANCHOR", ()) or ()),
                                     "color": list(getattr(cls, "POOF_COLOR", None) or getattr(cls, "PUFF_COLOR", None) or ())})
elif Path("src/dungeon/render/sprite_art.py").exists():
    out["layout"] = "sprite_art"
    from dungeon.render import sprite_art as art
    ids, notes = names_by_id([art]), comments([art])
    for n, s in art.SPRITES.items():
        out["sprites"][n] = record(n, s.frames, s.palette, s.outline, ids, notes)
else:
    out["layout"] = "spritebank"
    from dungeon.render import sprites as S
    ids, notes = names_by_id([S]), comments([S])
    def fake_anim(grids, palette, name, outline=True):
        out["sprites"][name] = record(name, grids, palette, outline, ids, notes)
        return [None] * len(grids)
    S._anim = fake_anim
    try:
        S.SpriteBank()
    except Exception as err:  # the bank also builds pygame surfaces we do not need
        out["bank_error"] = repr(err)
print(json.dumps(out))
"""


def _tree(work: Path, commit: str) -> Path:
    """The game folder at ``commit``, extracted once under ``work``."""
    d = work / "base" / commit
    if not d.exists():
        tar = subprocess.run(
            ["git", "archive", "--format=tar", f"{commit}:game"], cwd=REPO, check=True, capture_output=True
        ).stdout
        d.mkdir(parents=True)
        with tarfile.open(fileobj=io.BytesIO(tar)) as archive:
            archive.extractall(d, filter="data")
    return d


def _dump(game: Path) -> dict:
    r = subprocess.run([str(PYTHON), "-c", DUMP], cwd=game, capture_output=True, text=True, timeout=120)
    if r.returncode:
        raise RuntimeError(r.stderr.strip().splitlines()[-1])
    return json.loads(r.stdout.strip().splitlines()[-1])


def _same(a: dict, b: dict | None) -> bool:
    return b is not None and all(a[k] == b[k] for k in ("frames", "palette", "outline"))


def _effects_color(effects: str, kind: str) -> list[int] | None:
    """The colour old effects.py gives ``kind``, written as a dict entry or an ``if/elif`` branch."""
    m = re.search(rf'"{kind}":\s*\((\d+),\s*(\d+),\s*(\d+)\)', effects) or re.search(
        rf'kind == "{kind}":\s*\n\s*color = \((\d+),\s*(\d+),\s*(\d+)\)', effects
    )
    return [int(x) for x in m.groups()] if m else None


def _read_old_view(game: Path, kind: str, first_frame: list[str]) -> tuple[list[int], list[int], list[str]]:
    """ANCHOR and POOF_COLOR for the older layouts, from renderer.py and effects.py."""
    guessed = []
    renderer = (game / "src/dungeon/render/renderer.py").read_text()
    at = renderer.find(f'm.kind == "{kind}"')
    m = re.search(r"round\(m\.pos\.x\) - (\d+).*?round\(m\.pos\.y\) - (\d+)", renderer[at:], re.S) if at >= 0 else None
    if m:
        anchor = [int(m.group(1)), int(m.group(2))]
    else:
        anchor = [len(first_frame[0]) // 2, len(first_frame) - 1]
        guessed.append("ANCHOR")
    effects = (game / "src/dungeon/render/effects.py").read_text()
    poof = _effects_color(effects, kind)
    if poof is None:
        poof = [150, 190, 130]  # old effects.py's fallback, which the game drew for this kind too
        guessed.append("POOF_COLOR (game fallback)")
    return anchor, poof, guessed


def _grid_lines(grid: list[str], indent: str) -> list[str]:
    return [f'{indent}"{row}",' for row in grid]


def _code(kind: str, monster: dict, projectile: dict | None) -> str:
    """The python block for one pick, in the sprite prompt's format."""
    sprites = {**monster["sprites"], **(projectile["sprites"] if projectile else {})}
    palettes: dict[str, tuple[dict, dict]] = {}
    body: list[str] = []
    entries: dict[str, str] = {}
    defined: dict[str, list] = {}  # constant name -> its grids, so a grid two sprites share is written once

    def define(const: str, grids: list, lines: list[str]) -> None:
        if const in defined:
            if defined[const] != grids:
                raise RuntimeError(f"two different grids are both named {const}")
            return
        defined[const] = grids
        body.extend(lines)

    def palette_name(s: dict, fallback: str) -> str:
        name = s["palette_name"] or fallback
        if name not in palettes:
            palettes[name] = (s["palette"], s["comments"])
        return name

    for name, s in sprites.items():
        pal = palette_name(s, f"{name.split('_')[0].upper()}_PALETTE")
        if len(s["frames"]) > 1 or (s["frames_name"] and len(s["frames"]) == 1 and not s["grid_names"][0]):
            const = s["frames_name"] or name.upper()
            lines = [f"{const}: tuple[Grid, ...] = ("]
            for g in s["frames"]:
                lines += ["    (", *_grid_lines(g, "        "), "    ),"]
            define(const, s["frames"], [*lines, ")", ""])
            frames_expr = const
        else:
            const = s["grid_names"][0] or name.upper()
            define(const, s["frames"][:1], [f"{const}: Grid = (", *_grid_lines(s["frames"][0], "    "), ")", ""])
            frames_expr = f"({const},)"
        entries[name] = f'"{name}": SpriteSpec({frames_expr}, {pal}, outline={s["outline"]}),'

    head: list[str] = []
    for pal, (colors, notes) in palettes.items():
        head.append(f"{pal}: dict[str, RGBA] = {{")
        for letter, rgba in colors.items():
            note = f"  # {notes[letter]}" if letter in notes else ""
            head.append(f'    "{letter}": ({", ".join(map(str, rgba))}),{note}')
        head += ["}", ""]

    def view(v: dict, base: str, color_attr: str) -> list[str]:
        lines = ["", f"class {v['name']}({base}):", "    SPRITES = {"]
        lines += [f"        {entries[n]}" for n in v["sprites"]]
        lines += ["    }"]
        if base == "MonsterView":
            lines.append(f"    ANCHOR = ({v['ANCHOR'][0]}, {v['ANCHOR'][1]})")
        lines.append(f"    {color_attr} = ({', '.join(map(str, v['color']))})")
        return lines

    bases = "MonsterView, ProjectileView" if projectile else "MonsterView"
    lines = [
        "from __future__ import annotations",
        "",
        f"from dungeon.render.assets.base import {bases}",
        "from dungeon.render.pixels import RGBA, Grid, SpriteSpec",
        "",
        *head,
        *body,
        *view(monster, "MonsterView", "POOF_COLOR"),
    ]
    if projectile:
        lines += ["", *view(projectile, "ProjectileView", "PUFF_COLOR")]
    return "\n".join(lines).replace("\n\n\n\nclass", "\n\n\nclass") + "\n"


def extract_episode(work: Path, kind: str, run: Path) -> dict:
    """The sprite code, layout and base commit of the episode in ``run`` (its ``patch.diff`` and ``result.json``);
    ``work`` must lie outside any git tree, or ``git apply`` skips."""
    result = json.loads((run / "result.json").read_text())
    commit = result.get("base_commit") or result["grade"]["base_commit"]
    base = _tree(work, commit)
    game = work / "ep" / "__".join(run.parts[-3:])
    shutil.copytree(base, game)
    subprocess.run(["git", "apply", "-p1", str(run / "patch.diff")], cwd=game, check=True, capture_output=True)
    before, after = _dump(base), _dump(game)
    changed = {n: s for n, s in after["sprites"].items() if not _same(s, before["sprites"].get(n))}
    other = sorted(n for n in changed if not n.startswith(f"{kind}_"))
    guessed: list[str] = []

    if after["layout"] == "assets":
        views = {v["name"]: v for v in after["views"]}
        # the monster is the view whose sprites the episode drew: agents name sprites freely
        # (``knight_move`` for a jousting knight, or the bare kind), so a name prefix misses some
        mine = [v for v in views.values() if v["role"] == "monster" and any(n in changed for n in v["sprites"])]
        if len(mine) != 1:
            raise RuntimeError(f"{run}: expected one monster view with new sprites, found {[v['name'] for v in mine]}")
        monster = {**mine[0], "sprites": {n: after["sprites"][n] for n in mine[0]["sprites"]}}
        projs = [v for v in views.values() if v["role"] == "projectile" and any(n in changed for n in v["sprites"])]
        projectile = {**projs[0], "sprites": {n: after["sprites"][n] for n in projs[0]["sprites"]}} if projs else None
    else:
        own = {n: s for n, s in changed.items() if n.startswith(f"{kind}_")}
        first = next(iter(own.values()))["frames"][0]
        anchor, poof, guessed = _read_old_view(game, kind, first)
        monster = {"name": f"{kind.capitalize()}View", "sprites": own, "ANCHOR": anchor, "color": poof}
        projectile = None
        new_others = [n for n in other if n not in before["sprites"]]
        if new_others:  # a new sprite outside the kind's prefix is its projectile
            name = new_others[0]
            puff = _effects_color((game / "src/dungeon/render/effects.py").read_text(), name)
            if puff is None:
                puff = [180, 150, 110]  # old effects.py's projectile fallback
                guessed.append("PUFF_COLOR (game fallback)")
            projectile = {"name": f"{name.capitalize()}View", "sprites": {name: after["sprites"][name]}, "color": puff}
    return {
        "code": _code(kind, monster, projectile),
        "layout": after["layout"],
        "commit": commit,
        "changed_elsewhere": [
            n for n in other if n not in monster["sprites"] and not (projectile and n in projectile["sprites"])
        ],
        "guessed": guessed,
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="few_shot_"))
    manifest = []
    for kind, score, episode in PICKS:
        label = f"{kind}-{score}"
        model = episode.split("/")[0]
        folder = OUT / f"{label}__{model}"
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir()
        info = extract_episode(work, kind, RUNS / episode)
        (folder / "sprites.py").write_text(info.pop("code"))
        row = {"content": f"```python\n{(folder / 'sprites.py').read_text()}```", "expected_sprites": {}}
        check = check_sample(row, f"{kind}_{score}", folder / "png", SCALE, FLOOR)
        entry = {
            "kind": kind,
            "score": score,
            "episode": episode,
            "folder": folder.name,
            **info,
            "check": {k: check[k] for k in ("ok", "reason", "detail", "flags", "sprites")},
        }
        manifest.append(entry)
        status = "ok" if check["ok"] else f"REJECTED {check['reason']}: {check['detail']}"
        print(  # noqa: T201 (the run summary)
            f"{label:9} {model:40} {info['layout']:10} {status}  sprites={list(check['sprites'])}"
            f"  guessed={info['guessed']}  changed_elsewhere={info['changed_elsewhere']}"
        )
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    shutil.rmtree(work)


if __name__ == "__main__":
    main()
