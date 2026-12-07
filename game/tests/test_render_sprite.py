"""tools/render_sprite.py writes PNGs of exactly the SPRITES pixels, without pygame."""

import struct
import subprocess
import sys
import zlib
from pathlib import Path

from dungeon.render.assets.registry import SPRITES
from dungeon.render.pixels import grid_pixels

TOOL = Path(__file__).resolve().parents[1] / "tools" / "render_sprite.py"


def run_tool(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(TOOL), *args], capture_output=True, text=True, check=False
    )


def decode_png(data: bytes) -> list[list[tuple[int, ...]]]:
    """Rows of RGBA pixels from an 8-bit RGBA, filter-0 PNG, checking every chunk's CRC."""
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos, idat, width, height = 8, b"", 0, 0
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos : pos + 4])
        kind, body = data[pos + 4 : pos + 8], data[pos + 8 : pos + 8 + length]
        (crc,) = struct.unpack(">I", data[pos + 8 + length : pos + 12 + length])
        assert crc == zlib.crc32(kind + body), kind
        if kind == b"IHDR":
            width, height, depth, color_type = struct.unpack(">IIBB", body[:10])
            assert (depth, color_type) == (8, 6)
        elif kind == b"IDAT":
            idat += body
        pos += 12 + length
    raw = zlib.decompress(idat)
    stride = 1 + 4 * width
    rows = []
    for y in range(height):
        line = raw[y * stride : (y + 1) * stride]
        assert line[0] == 0
        rows.append([tuple(line[1 + 4 * x : 5 + 4 * x]) for x in range(width)])
    return rows


def test_bullet_png_matches_grid_pixels(tmp_path: Path) -> None:
    out = tmp_path / "bullet.png"
    result = run_tool("bullet", "--scale", "1", "--background", "#000000", "--out", str(out))
    assert result.returncode == 0, result.stderr
    spec = SPRITES["bullet"]
    expected = grid_pixels(spec.frames[0], spec.palette, "bullet", spec.outline)
    rows = decode_png(out.read_bytes())
    opaque = [[c if c[3] else (0, 0, 0, 255) for c in row] for row in expected]
    assert rows == [list(row) for row in opaque]


def test_frames_are_laid_out_side_by_side_and_scaled(tmp_path: Path) -> None:
    out = tmp_path / "wolf.png"
    assert run_tool("wolf_run", "--scale", "3", "--out", str(out)).returncode == 0
    frames = SPRITES["wolf_run"].frames
    width = sum(len(g[0]) for g in frames) + (len(frames) - 1)  # 1-pixel gap between frames
    rows = decode_png(out.read_bytes())
    assert (len(rows[0]), len(rows)) == (width * 3, len(frames[0]) * 3)


def test_list_and_errors() -> None:
    listed = run_tool("--list")
    assert listed.returncode == 0
    assert all(name in listed.stdout for name in SPRITES)
    unknown = run_tool("no_such_sprite")
    assert unknown.returncode != 0
    assert "no sprite 'no_such_sprite'" in unknown.stderr
