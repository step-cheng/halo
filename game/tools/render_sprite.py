"""Render the game's sprites to PNG, without pygame or a display.

    python tools/render_sprite.py --list
    python tools/render_sprite.py wolf_run                      # every frame, left to right
    python tools/render_sprite.py troll_drawn --flip --scale 12 --out troll.png
    python tools/render_sprite.py --grid SNAKE_SPIT --palette SNAKE_PALETTE --outline

NAME is an entry of ``SPRITES`` in ``src/dungeon/render/assets/registry.py``: every sprite of
every registered asset, exactly as the game builds it (frames, palette, outline). ``--grid``
renders a grid constant of any ``render/assets`` module that no view uses yet, with a
``--palette`` constant from the same modules. ``--game`` picks the game folder (default: the one
holding this script), so the tool renders a sandbox workspace's own code. Background ``#2e323e``
is the game's floor colour.
"""

from __future__ import annotations

import argparse
import importlib
import pkgutil
import struct
import sys
import zlib
from pathlib import Path
from types import SimpleNamespace

RGBA = tuple[int, int, int, int]
CHECKER: tuple[RGBA, RGBA] = ((204, 204, 204, 255), (153, 153, 153, 255))
CHECKER_CELL = 4  # output pixels per checkerboard square


def load_art(game: Path) -> SimpleNamespace:
    """The public constants of every ``dungeon.render.assets`` module, plus ``SPRITES`` and
    ``grid_pixels``, from ``game``'s own ``src`` ahead of any installed copy."""
    sys.path.insert(0, str(game.resolve() / "src"))
    from dungeon.render import assets, pixels
    from dungeon.render.assets import registry

    names = {}
    for info in pkgutil.iter_modules(assets.__path__):
        module = importlib.import_module(f"dungeon.render.assets.{info.name}")
        names.update({k: v for k, v in vars(module).items() if not k.startswith("_")})
    names["SPRITES"] = registry.SPRITES
    names["grid_pixels"] = pixels.grid_pixels
    return SimpleNamespace(**names)


def grids_by_name(art: SimpleNamespace) -> dict[str, tuple[tuple[str, ...], ...]]:
    """Public module constants that are a grid or a tuple of grids, as frames (``_`` names are
    building blocks such as ``_WOLF_TOP``, not sprites)."""
    found = {}
    for name, value in vars(art).items():
        if name.startswith("_") or not name.isupper() or not isinstance(value, tuple) or not value:
            continue
        if all(isinstance(row, str) for row in value):
            found[name] = (value,)
        elif all(isinstance(g, tuple) and g and all(isinstance(r, str) for r in g) for g in value):
            found[name] = value
    return found


def unused_grids(art: SimpleNamespace) -> list[str]:
    """Grid constants whose frames no ``SPRITES`` entry draws."""
    drawn = {frame for spec in art.SPRITES.values() for frame in spec.frames}
    return [
        name
        for name, frames in grids_by_name(art).items()
        if not any(frame in drawn for frame in frames)
    ]


def render_frames(
    art: SimpleNamespace,
    frames: tuple[tuple[str, ...], ...],
    palette: dict,
    name: str,
    outline: bool,
) -> list[tuple[tuple[RGBA, ...], ...]]:
    return [art.grid_pixels(g, palette, f"{name}[{i}]", outline) for i, g in enumerate(frames)]


def compose(
    frames: list[tuple[tuple[RGBA, ...], ...]], scale: int, background: RGBA | None, gap: int = 1
) -> list[list[RGBA]]:
    """Frames side by side (``gap`` sprite pixels apart), upscaled, over ``background`` or a
    checkerboard where ``background`` is None."""
    height = max(len(f) for f in frames)
    width = sum(len(f[0]) for f in frames) + gap * (len(frames) - 1)
    canvas: list[list[RGBA | None]] = [[None] * width for _ in range(height)]
    left = 0
    for frame in frames:
        for y, row in enumerate(frame):
            for x, color in enumerate(row):
                canvas[y][left + x] = color
        left += len(frame[0]) + gap
    out = []
    for y in range(height * scale):
        row = []
        for x in range(width * scale):
            color = canvas[y // scale][x // scale]
            under = background or CHECKER[(x // CHECKER_CELL + y // CHECKER_CELL) % 2]
            row.append(_over(color, under) if color else under)
        out.append(row)
    return out


def _over(color: RGBA, under: RGBA) -> RGBA:
    alpha = color[3] / 255
    return (
        round(color[0] * alpha + under[0] * (1 - alpha)),
        round(color[1] * alpha + under[1] * (1 - alpha)),
        round(color[2] * alpha + under[2] * (1 - alpha)),
        255,
    )


def encode_png(rows: list[list[RGBA]]) -> bytes:
    """An 8-bit RGBA PNG of ``rows``."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    height, width = len(rows), len(rows[0])
    raw = b"".join(b"\x00" + bytes(v for px in row for v in px) for row in rows)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )


def _parse_color(text: str) -> RGBA | None:
    if text == "checker":
        return None
    value = text.lstrip("#")
    if len(value) != 6:
        raise argparse.ArgumentTypeError(f"background must be 'checker' or #RRGGBB, got {text!r}")
    return (int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16), 255)


def _list(art: SimpleNamespace) -> None:
    print("Sprites the game draws (SPRITES):")
    for name, spec in art.SPRITES.items():
        h, w = len(spec.frames[0]), len(spec.frames[0][0])
        outline = "outlined" if spec.outline else "no outline"
        print(f"  {name:<14} {len(spec.frames)} frame(s)  {w}x{h}  {outline}")
    unused = unused_grids(art)
    if unused:
        print("Grid constants no SPRITES entry draws: " + ", ".join(unused))


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__.splitlines()[0], formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("name", nargs="?", help="a SPRITES entry, e.g. wolf_run")
    parser.add_argument("--list", action="store_true", help="list sprites and unused grids")
    parser.add_argument("--grid", help="render this grid constant instead of a SPRITES entry")
    parser.add_argument("--palette", help="palette constant for --grid")
    parser.add_argument("--outline", action="store_true", help="outline a --grid render")
    parser.add_argument("--frame", type=int, help="only this frame (default: all)")
    parser.add_argument("--flip", action="store_true", help="mirror, as for a left-facing sprite")
    parser.add_argument("--scale", type=int, default=8, help="output pixels per sprite pixel")
    parser.add_argument("--background", type=_parse_color, default=None, help="checker or #RRGGBB")
    parser.add_argument("--game", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--out", type=Path, help="default: <name>.png")
    args = parser.parse_args()

    art = load_art(args.game)
    if args.list:
        _list(art)
        return 0
    if args.grid:
        grids = grids_by_name(art)
        if args.grid not in grids:
            parser.error(f"no grid constant {args.grid!r}; grids: {', '.join(grids)}")
        palette = getattr(art, args.palette or "", None)
        if not isinstance(palette, dict):
            palettes = [n for n in vars(art) if n.endswith("_PALETTE")]
            parser.error(f"--grid needs --palette, one of: {', '.join(palettes)}")
        name, frames, outline = args.grid, grids[args.grid], args.outline
    elif args.name:
        if args.name not in art.SPRITES:
            parser.error(f"no sprite {args.name!r}; sprites: {', '.join(art.SPRITES)}")
        spec = art.SPRITES[args.name]
        name, frames, palette, outline = args.name, spec.frames, spec.palette, spec.outline
    else:
        parser.error("give a sprite name, --grid or --list")

    if args.frame is not None:
        if not 0 <= args.frame < len(frames):
            parser.error(f"{name} has frames 0..{len(frames) - 1}")
        frames = (frames[args.frame],)
    if args.flip:
        frames = tuple(tuple(row[::-1] for row in g) for g in frames)
    try:
        pixels = render_frames(art, frames, palette, name, outline)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    out = args.out or Path(f"{name}.png")
    out.write_bytes(encode_png(compose(pixels, args.scale, args.background)))
    h, w = len(frames[0]), len(frames[0][0])
    print(f"wrote {out}: {name}, {len(frames)} frame(s) of {w}x{h} at {args.scale}x")
    return 0


if __name__ == "__main__":
    sys.exit(main())
