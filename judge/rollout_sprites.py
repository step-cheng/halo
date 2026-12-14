"""The sprites a rollout drew: as one module of sprite code the judges can run (``load_rows``), or as the area's probe
prints them for the reward (``probe_episode``).

A rollout's ``patch.diff`` is applied onto the game at its base commit, the game's sprites and view
classes are read before and after with the game's interpreter, and the monster view whose sprites the
patch added or changed is written out with its projectile's view: palettes, grids written in full, then
the view classes with ``SPRITES``, ``ANCHOR`` and ``POOF_COLOR`` (``PUFF_COLOR`` on a projectile).
"""

from __future__ import annotations

import io
import json
import secrets
import shutil
import subprocess
import tarfile
from pathlib import Path

from sprite_code import load_rows

# isort: split
from sprite_judge import SpriteRow  # Halo's dungeon package, which importing sprite_code puts on sys.path

REPO = Path(__file__).resolve().parents[1]
PYTHON = REPO / "game/.venv/bin/python"
DUNGEON = REPO / "halo/environments/tasks/dungeon"
PROBE_SECONDS = 300  # the grader's PROBE_TIMEOUT

# Run inside a game tree: prints every sprite as JSON, with the module names of its grids and
# palette, the palette's comments, and the view classes.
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

if not Path("src/dungeon/render/assets/registry.py").exists():
    sys.exit("this game tree predates render/assets/: its sprites have no view classes to read")
out = {"sprites": {}, "views": []}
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
    """Every sprite and view of the game tree ``game``, read by ``DUMP`` with the game's interpreter."""
    r = subprocess.run([str(PYTHON), "-c", DUMP], cwd=game, capture_output=True, text=True, timeout=120)
    if r.returncode:
        raise RuntimeError(r.stderr.strip().splitlines()[-1])
    return json.loads(r.stdout.strip().splitlines()[-1])


def _same(a: dict, b: dict | None) -> bool:
    return b is not None and all(a[k] == b[k] for k in ("frames", "palette", "outline"))


def _grid_lines(grid: list[str], indent: str) -> list[str]:
    return [f'{indent}"{row}",' for row in grid]


def _code(monster: dict, projectile: dict | None) -> str:
    """The monster's and its projectile's sprites as one module in the game's asset format."""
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


def _patched(work: Path, episode: Path) -> tuple[Path, Path]:
    """The game at the episode's base commit, and a copy of it with the episode's ``patch.diff`` applied."""
    result = json.loads((episode / "result.json").read_text())
    base = _tree(work, result.get("base_commit") or result["grade"]["base_commit"])
    game = work / "ep" / "__".join(episode.parts[-3:])
    shutil.rmtree(game, ignore_errors=True)  # a fresh copy each time: an earlier run may have left files in it
    shutil.copytree(base, game)
    subprocess.run(["git", "apply", "-p1", str(episode / "patch.diff")], cwd=game, check=True, capture_output=True)
    return base, game


def extract_episode(work: Path, episode: Path) -> str:
    """The sprite code of the rollout in ``episode`` (its ``patch.diff`` and ``result.json``); raises
    RuntimeError unless the patch drew exactly one monster view. ``work`` must lie outside any git
    tree, or ``git apply`` skips the patch."""
    base, game = _patched(work, episode)
    before, after = _dump(base), _dump(game)
    changed = {n for n, s in after["sprites"].items() if not _same(s, before["sprites"].get(n))}
    views = {v["name"]: v for v in after["views"]}
    # the monster is the view whose sprites the episode drew: agents name sprites freely
    # (``knight_move`` for a jousting knight, or the bare kind), so a name prefix misses some
    mine = [v for v in views.values() if v["role"] == "monster" and any(n in changed for n in v["sprites"])]
    if len(mine) != 1:
        raise RuntimeError(f"{episode}: expected one monster view with new sprites, found {[v['name'] for v in mine]}")
    monster = {**mine[0], "sprites": {n: after["sprites"][n] for n in mine[0]["sprites"]}}
    projs = [v for v in views.values() if v["role"] == "projectile" and any(n in changed for n in v["sprites"])]
    projectile = {**projs[0], "sprites": {n: after["sprites"][n] for n in projs[0]["sprites"]}} if projs else None
    return _code(monster, projectile)


# Run in a patched game tree beside a copy of probe_lib: the sprite rows of the one weapon view the patch registered
# and of the projectile views it added, through the probe's own encoder.
REGISTERED = r"""
import json, sys
sys.path[:0] = [".task_registered", "src"]
from dungeon.render.assets.registry import PROJECTILE_VIEWS, WEAPON_VIEWS
from probe_lib import SHIPPED_PROJECTILES, sprite_rows
weapons = [k for k in WEAPON_VIEWS if k != "pistol"]
if len(weapons) != 1:
    sys.exit(f"expected one new weapon view, found {weapons}")
views = [("weapon", WEAPON_VIEWS[weapons[0]])]
views += [("projectile", view) for k, view in PROJECTILE_VIEWS.items() if k not in SHIPPED_PROJECTILES]
print(json.dumps(sprite_rows(views)))
"""


def probe_episode(work: Path, episode: Path, area: str) -> dict:
    """The JSON the ``area`` probe prints on the rollout's patched game, run as the grader's ``run_probe`` runs it
    (``probe_boot`` and ``probe_lib`` beside it, the nonce on stdin), so its ``sprites`` are what the reward judges.
    Raises RuntimeError when the probe prints no result; ``work`` must lie outside any git tree."""
    game = _patched(work, episode)[1]
    nonce = secrets.token_hex(8)
    folder = game / f".task_probe_{nonce}"
    folder.mkdir()
    for name in ("probe_boot.py", "probe_lib.py"):
        shutil.copy(DUNGEON / name, folder / name)
    shutil.copy(DUNGEON / area / "probe.py", folder / "probe.py")
    r = subprocess.run(
        [str(PYTHON), "-I", "-B", f"{folder.name}/probe.py"], cwd=game, input=f"{nonce}\n[]\n",
        capture_output=True, text=True, timeout=PROBE_SECONDS,
        env={"PYTHONDONTWRITEBYTECODE": "1", "PATH": "/usr/bin:/bin", "HOME": str(work)},  # none of this host's secrets
    )  # fmt: skip
    lines = [line for line in r.stdout.splitlines() if line.startswith(nonce)]
    if not lines:
        raise RuntimeError(f"{episode}: the {area} probe printed no result: {r.stderr.strip()[-300:]}")
    return json.loads(lines[-1][len(nonce) :])


def registered_weapon_rows(work: Path, episode: Path) -> list[dict]:
    """The sprite rows of the one new weapon view the rollout registered and of its new projectile views, drawn as
    the new-weapons probe draws them, for a rollout that never equipped its weapon (the probe then sees the pistol).
    Raises RuntimeError unless exactly one new weapon view is registered."""
    game = _patched(work, episode)[1]
    (game / ".task_registered").mkdir()
    shutil.copy(DUNGEON / "probe_lib.py", game / ".task_registered" / "probe_lib.py")
    r = subprocess.run(
        [str(PYTHON), "-I", "-B", "-c", REGISTERED], cwd=game, capture_output=True, text=True, timeout=PROBE_SECONDS,
        env={"PYTHONDONTWRITEBYTECODE": "1", "PATH": "/usr/bin:/bin", "HOME": str(work)},
    )  # fmt: skip
    if r.returncode:
        raise RuntimeError(f"{episode}: {r.stderr.strip().splitlines()[-1] if r.stderr.strip() else r.returncode}")
    return json.loads(r.stdout.strip().splitlines()[-1])


def sheet_rows(work: Path, episode: Path, area: str, module: str) -> tuple[list[SpriteRow], dict[str, str], bool]:
    """The rollout's sheet rows as the judges draw them, the files they came from (a new monster's sprite code as
    ``sprites.py``, a new weapon's probe rows as ``rows.json``), and whether the hero equipped the weapon (always true
    for a monster). Raises RuntimeError, or ``Rejected`` for sprite code the game cannot draw, when nothing renders."""
    if area == "new_monsters":
        code = extract_episode(work, episode)
        return load_rows(code, module), {"sprites.py": code}, True
    printed = (probe_episode(work, episode, area).get("weapon") or {}).get("sprites")
    equipped = printed != []
    if not equipped:  # the hero still holds the pistol: draw the weapon the rollout registered
        printed = registered_weapon_rows(work, episode)
    if not isinstance(printed, list) or not printed:
        raise RuntimeError(f"the probe read no new weapon sprites: {printed}")
    return [SpriteRow.from_probe(row) for row in printed], {"rows.json": json.dumps(printed)}, equipped
