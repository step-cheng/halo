"""Check the expert's sprite answers against the generation rules and render each passing sample's sprites to PNG.

A sample is rejected when its code is missing, imports anything outside ``ALLOWED_IMPORTS``, fails to run, defines
no single monster view with valid ``SPRITES``, ``ANCHOR`` and ``POOF_COLOR``, holds a grid the game cannot draw
(rows of unequal width, a letter missing from the palette) or renders a PNG that does not decode. Softer problems
are flagged and kept, among them a ``SPRITES`` count that differs from the pool's ``expected_sprites``. A sample
rejected only for its grids or palette still gets a ``preview/`` render, for viewing, and every sheet is copied
into ``gallery/`` under a name that says whose it is.

    python3 data/sprites/check_sprites.py data/sprites/expert/tests/*.jsonl
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import shutil
import signal
import struct
import sys
import types
import zlib
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
GAME = HERE.parents[1] / "game"
sys.path[:0] = [str(GAME / "src"), str(GAME / "tools")]

from dungeon.render.assets.base import MonsterView, ProjectileView  # noqa: E402
from dungeon.render.pixels import SpriteSpec, grid_pixels  # noqa: E402
from generate_prompt_template import ALLOWED_IMPORTS  # noqa: E402
from render_sprite import compose, encode_png  # noqa: E402

FLOOR = (46, 50, 62, 255)  # the game's floor colour, #2e323e
CODE_BLOCK = re.compile(r"```python\n(.*?)```", re.S)
# Names generated code may not touch: it is executed, and sprite code needs none of them.
FORBIDDEN_NAMES = {
    "open", "exec", "eval", "compile", "__import__", "globals", "locals", "vars",
    "getattr", "setattr", "delattr", "input", "breakpoint", "exit", "quit",
}  # fmt: skip
EXEC_SECONDS = 10
SHEET_GAP = 2  # sprite pixels between the rows of the contact sheet
PREVIEW_MISSING = (255, 0, 255, 255)  # a preview draws a letter missing from the palette in magenta
PREVIEWABLE = {"grid", "palette"}  # rejections whose code ran and whose sprites can still be drawn


class Rejected(Exception):
    """A sample that breaks a hard rule; ``reason`` is a short code for the summary."""

    def __init__(self, reason: str, detail: str) -> None:
        super().__init__(f"{reason}: {detail}")
        self.reason = reason


def _extract_code(content: str | None, flags: list[str]) -> str:
    blocks = CODE_BLOCK.findall(content or "")
    if not blocks:
        raise Rejected("no_code", "no ```python block in the answer")
    if len(blocks) > 1:
        flags.append(f"code_blocks:{len(blocks)}")
    return blocks[-1]


def _screen(code: str) -> None:
    """Raise Rejected unless ``code`` parses and imports and touches only what sprite code needs."""
    try:
        tree = ast.parse(code)
    except SyntaxError as err:
        raise Rejected("syntax", f"line {err.lineno}: {err.msg}") from None
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            raise Rejected("import", f"import {', '.join(a.name for a in node.names)}")
        if isinstance(node, ast.ImportFrom) and node.module != "__future__":
            allowed = ALLOWED_IMPORTS.get(node.module or "", ())
            bad = [a.name for a in node.names if a.name not in allowed]
            if bad:
                raise Rejected("import", f"from {node.module} import {', '.join(bad)}")
        if isinstance(node, ast.Name) and node.id in FORBIDDEN_NAMES:
            raise Rejected("unsafe", f"uses {node.id}")
        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            raise Rejected("unsafe", f"uses .{node.attr}")


def _timeout(signum: int, frame: object) -> None:
    raise TimeoutError(f"ran longer than {EXEC_SECONDS}s")


def _execute(code: str, name: str) -> dict:
    """Run ``code`` as module ``name`` and return its namespace."""
    module = types.ModuleType(name)
    sys.modules[name] = module
    previous = signal.signal(signal.SIGALRM, _timeout)
    signal.alarm(EXEC_SECONDS)
    try:
        exec(compile(code, f"<{name}>", "exec"), module.__dict__)  # noqa: S102 (screened by _screen)
    except Exception as err:
        raise Rejected("runtime", f"{type(err).__name__}: {err}") from None
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous)
        sys.modules.pop(name, None)
    return module.__dict__


def _is_color(value: object, channels: int) -> bool:
    return (
        isinstance(value, tuple)
        and len(value) == channels
        and all(isinstance(c, int) and 0 <= c <= 255 for c in value)
    )


def _check_view(view: type, color_attr: str) -> None:
    """Raise Rejected unless ``view`` sets ``SPRITES`` and ``color_attr`` in the shapes the game reads."""
    missing = [a for a in ("SPRITES", color_attr) if a not in vars(view)]
    if missing:
        raise Rejected("view_attrs", f"{view.__name__} does not set {', '.join(missing)}")
    sprites = view.SPRITES
    if not isinstance(sprites, dict) or not sprites:
        raise Rejected("view_attrs", f"{view.__name__}.SPRITES is not a non-empty dict")
    if not _is_color(getattr(view, color_attr), 3):
        raise Rejected("view_attrs", f"{view.__name__}.{color_attr} is not an (r, g, b) tuple")
    for name, spec in sprites.items():
        if not isinstance(name, str) or not isinstance(spec, SpriteSpec):
            raise Rejected("sprite_spec", f"{view.__name__}.SPRITES[{name!r}] is not a SpriteSpec")
        frames = spec.frames
        if not isinstance(frames, tuple | list) or not frames:
            raise Rejected("sprite_spec", f"{name}: frames is not a non-empty tuple of grids")
        for i, grid in enumerate(frames):
            if not isinstance(grid, tuple | list) or not grid or not all(isinstance(r, str) for r in grid):
                raise Rejected("sprite_spec", f"{name}[{i}] is not a grid (a tuple of strings)")
        if not isinstance(spec.palette, dict) or not spec.palette:
            raise Rejected("palette", f"{name}: palette is not a non-empty dict")
        for key, color in spec.palette.items():
            if not isinstance(key, str) or len(key) != 1 or key == ".":
                raise Rejected("palette", f"{name}: palette key {key!r} is not one character other than '.'")
            if not _is_color(color, 4):
                raise Rejected("palette", f"{name}: palette {key!r} is {color!r}, not an (r, g, b, a) tuple")
        for i, grid in enumerate(frames):
            if not any(ch != "." for row in grid for ch in row):
                raise Rejected("empty_sprite", f"{name}[{i}] has no filled pixel")
            try:
                grid_pixels(tuple(grid), spec.palette, f"{name}[{i}]", spec.outline)
            except ValueError as err:
                raise Rejected("grid", str(err)) from None


def _view_classes(namespace: dict, module: str) -> tuple[list[type], list[type]]:
    classes = [v for v in namespace.values() if isinstance(v, type) and v.__module__ == module]
    return [c for c in classes if issubclass(c, MonsterView)], [c for c in classes if issubclass(c, ProjectileView)]


def _views(namespace: dict, module: str) -> tuple[type, list[type]]:
    monsters, projectiles = _view_classes(namespace, module)
    if len(monsters) != 1:
        raise Rejected("monster_view", f"{len(monsters)} MonsterView subclasses, expected 1")
    monster = monsters[0]
    _check_view(monster, "POOF_COLOR")
    anchor = vars(monster).get("ANCHOR")
    if not (isinstance(anchor, tuple) and len(anchor) == 2 and all(isinstance(v, int) for v in anchor)):
        raise Rejected("view_attrs", f"{monster.__name__}.ANCHOR is not an (x, y) tuple of ints")
    for view in projectiles:
        _check_view(view, "PUFF_COLOR")
    return monster, projectiles


def _flags(monster: type, projectiles: list[type], expected: dict[str, int], projectile: str | None) -> list[str]:
    """The soft problems: kept, but worth a look by the judge or a person."""
    flags = []
    names = [n for view in (monster, *projectiles) for n in view.SPRITES]
    if len(names) != len(expected):
        flags.append(f"sprite_count:{len(names)}!={len(expected)}")
    if len(set(names)) != len(names):
        flags.append("duplicate_sprite_name")
    if projectile and not projectiles:
        flags.append("no_projectile_view")
    if projectiles and not projectile:
        flags.append("unrequested_projectile_view")
    for view in (monster, *projectiles):
        methods = [k for k, v in vars(view).items() if callable(v) and not k.startswith("__")]
        if methods:
            flags.append(f"methods:{view.__name__}.{','.join(methods)}")
        for name, spec in view.SPRITES.items():
            if len({(len(g[0]), len(g)) for g in spec.frames}) > 1:
                flags.append(f"frame_sizes:{name}")
            if spec.outline and any(_touches_edge(g) for g in spec.frames):
                flags.append(f"edge:{name}")
    body = next(iter(monster.SPRITES.values())).frames[0]
    x, y = monster.ANCHOR
    if not (0 <= x < len(body[0]) and 0 <= y < len(body)):
        flags.append("anchor_off_canvas")
    return flags


def _touches_edge(grid: tuple[str, ...]) -> bool:
    """A filled pixel on the canvas border, where the outline has no room."""
    return any(ch != "." for ch in grid[0] + grid[-1]) or any(r[0] != "." or r[-1] != "." for r in grid)


def _verify_png(data: bytes, width: int, height: int) -> None:
    """Raise Rejected unless ``data`` decodes as a ``width`` x ``height`` RGBA PNG."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise Rejected("png", "bad signature")
    pos, idat, size = 8, b"", None
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos : pos + 4])
        kind, body = data[pos + 4 : pos + 8], data[pos + 8 : pos + 8 + length]
        if zlib.crc32(kind + body) != struct.unpack(">I", data[pos + 8 + length : pos + 12 + length])[0]:
            raise Rejected("png", f"bad CRC in {kind!r}")
        if kind == b"IHDR":
            size = struct.unpack(">II", body[:8])
        elif kind == b"IDAT":
            idat += body
        pos += 12 + length
    if size != (width, height):
        raise Rejected("png", f"size {size}, expected {(width, height)}")
    if len(zlib.decompress(idat)) != height * (1 + 4 * width):
        raise Rejected("png", "pixel data does not match the size")


def _render(
    sprites: list[tuple[str, str, SpriteSpec]], out: Path, scale: int, background: tuple | None
) -> dict[str, dict]:
    """One PNG per ``(view, name, spec)`` sprite (its frames left to right) plus ``sheet.png`` with all stacked."""
    out.mkdir(parents=True, exist_ok=True)
    rendered, images = {}, []
    for view, name, spec in sprites:
        frames = [grid_pixels(tuple(g), spec.palette, f"{name}[{i}]", spec.outline) for i, g in enumerate(spec.frames)]
        image = compose(frames, scale, background)
        data = encode_png(image)
        _verify_png(data, len(image[0]), len(image))
        (out / f"{name}.png").write_bytes(data)
        images.append(image)
        rendered[name] = {
            "view": view,
            "frames": len(spec.frames),
            "size": [len(spec.frames[0][0]), len(spec.frames[0])],
            "outline": spec.outline,
            "png": str(out / f"{name}.png"),
        }
    pad = background or FLOOR
    width = max(len(img[0]) for img in images)
    sheet = []
    for img in images:
        if sheet:
            sheet += [[pad] * width for _ in range(SHEET_GAP * scale)]
        sheet += [row + [pad] * (width - len(row)) for row in img]
    data = encode_png(sheet)
    _verify_png(data, width, len(sheet))
    (out / "sheet.png").write_bytes(data)
    return rendered


def _sprites(views: list[type]) -> list[tuple[str, str, SpriteSpec]]:
    return [(view.__name__, name, spec) for view in views for name, spec in view.SPRITES.items()]


def _preview_spec(spec: SpriteSpec) -> SpriteSpec | None:
    """``spec`` made drawable for viewing: short rows padded with ``.``, unknown letters magenta; None if no grid."""
    frames = [g for g in spec.frames if isinstance(g, tuple | list) and g and all(isinstance(r, str) for r in g)]
    frames = [tuple(r.ljust(max(map(len, g)), ".") for r in g) for g in frames if max(map(len, g))]
    if not frames or not isinstance(spec.palette, dict):
        return None
    palette = {
        k: (*v, 255)[:4] if isinstance(v, tuple) and len(v) in (3, 4) else PREVIEW_MISSING
        for k, v in spec.palette.items()
        if isinstance(k, str) and len(k) == 1
    }
    palette.update({ch: PREVIEW_MISSING for g in frames for r in g for ch in r if ch != "." and ch not in palette})
    return SpriteSpec(tuple(frames), palette, bool(spec.outline))


def _render_preview(namespace: dict, module: str, out: Path, scale: int, background: tuple | None) -> None:
    monsters, projectiles = _view_classes(namespace, module)
    sprites = []
    for view in (*monsters, *projectiles):
        entries = vars(view).get("SPRITES")
        for name, spec in (entries if isinstance(entries, dict) else {}).items():
            fixed = _preview_spec(spec) if isinstance(spec, SpriteSpec) else None
            if fixed:
                sprites.append((view.__name__, str(name), fixed))
    if sprites:
        _render(sprites, out, scale, background)


def check_sample(row: dict, name: str, out: Path, scale: int, background: tuple | None) -> dict:
    """The verdict on one generated sample, rendering its sprites under ``out`` (``out/preview`` if rejected)."""
    flags: list[str] = []
    result = {"ok": False, "reason": None, "detail": None, "flags": flags, "sprites": {}, "sheet": None}
    namespace = None
    try:
        code = _extract_code(row.get("content"), flags)
        _screen(code)
        namespace = _execute(code, name)
        monster, projectiles = _views(namespace, name)
        flags += _flags(monster, projectiles, row["expected_sprites"], row.get("projectile"))
        result["sprites"] = _render(_sprites([monster, *projectiles]), out, scale, background)
        result["sheet"] = str(out / "sheet.png")
        result["ok"] = True
    except Rejected as err:
        result["reason"], result["detail"] = err.reason, str(err)
        if err.reason in PREVIEWABLE and namespace is not None:
            _render_preview(namespace, name, out / "preview", scale, background)
            result["sheet"] = str(out / "preview" / "sheet.png")
    return result


def _write_gallery(results: list[dict], gallery: Path) -> None:
    """Copy every sheet into ``gallery`` as ``<model>__<effort>__<kind>__s<sample>__<PASS or FAIL-reason>.png``."""
    if gallery.exists():
        shutil.rmtree(gallery)
    gallery.mkdir(parents=True)
    for r in results:
        if not r["sheet"]:
            continue
        effort = f"{r['reasoning_effort']}-{r['effort_in']}" if r["reasoning_effort"] else "default"
        verdict = "PASS" if r["ok"] else f"FAIL-{r['reason']}"
        model = r["model"].split("/")[-1]
        shutil.copyfile(r["sheet"], gallery / f"{model}__{effort}__{r['kind']}__s{r['sample']}__{verdict}.png")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("inputs", nargs="+", type=Path, help="generate_sprites.py output JSONL files")
    parser.add_argument("--out", type=Path, default=HERE / "checked", help="results and PNGs go here")
    parser.add_argument("--scale", type=int, default=8, help="PNG pixels per sprite pixel")
    parser.add_argument("--checker", action="store_true", help="checkerboard background instead of the floor")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    background = None if args.checker else FLOOR
    every = []
    for path in args.inputs:
        out_dir = args.out / path.stem
        results, by_model = [], {}
        for line, row in enumerate(map(json.loads, path.read_text().splitlines()), 1):
            name = f"{line:03d}_{row['kind']}_{row['sample']}"
            verdict = check_sample(row, f"expert_{row['kind']}", out_dir / name, args.scale, background)
            keep = ("kind", "family", "difficulty", "split", "sample", "model", "reasoning_effort", "effort_in")
            usage = row.get("usage") or {}
            tokens = [
                usage.get("completion_tokens"),
                (usage.get("completion_tokens_details") or {}).get("reasoning_tokens"),
            ]
            results.append(
                {"source": str(path), "line": line, **{k: row.get(k) for k in keep}, "tokens": tokens, **verdict}
            )
            stats = by_model.setdefault((row["model"], row.get("reasoning_effort")), Counter())
            stats["samples"] += 1
            stats["pass" if verdict["ok"] else f"reject:{verdict['reason']}"] += 1
            stats.update(f"flag:{f.split(':')[0]}" for f in verdict["flags"])
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "results.jsonl").write_text("".join(json.dumps(r) + "\n" for r in results))
        every += results
        print(f"{path.name} -> {out_dir}/results.jsonl")
        for (model, effort), stats in sorted(by_model.items(), key=lambda kv: (kv[0][0], str(kv[0][1]))):
            print(f"  {model} [{effort or 'default'}]: {dict(stats)}")
    _write_gallery(every, args.out / "gallery")
    print(f"gallery: {args.out / 'gallery'}")


if __name__ == "__main__":
    main()
