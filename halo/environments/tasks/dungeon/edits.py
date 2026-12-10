"""Text edits that reference solutions make to a game workspace's files. Each one changes text that must occur exactly
once, so a base game that drifted from what a reference was written against fails loudly instead of yielding a
reference that silently does nothing."""

from __future__ import annotations

import re
from typing import Any

from halo.environments.tasks.dungeon.task import Files

CONFIG = "src/dungeon/config.py"


def replace_once(files: Files, path: str, old: str, new: str) -> None:
    text = files[path]
    n = text.count(old)
    if n != 1:
        raise ValueError(f"reference edit expects exactly one {old[:60]!r} in {path}, found {n}")
    files[path] = text.replace(old, new)


def set_config(files: Files, section: str, field: str, value: Any) -> None:
    """Set ``field``'s default in config.py's ``section`` dataclass (e.g. GunConfig.fire_cooldown)."""
    text = files[CONFIG]
    start = text.index(f"class {section}:")
    end = text.find("\n@dataclass", start)
    end = len(text) if end < 0 else end
    body = text[start:end]
    pattern = re.compile(rf"^(    {field}: [^=]+= )([^\s#]+)", re.M)
    if len(pattern.findall(body)) != 1:
        raise ValueError(f"{section}.{field} is not a single field with a default in {CONFIG}")
    files[CONFIG] = text[:start] + pattern.sub(lambda m: m.group(1) + repr(value), body) + text[end:]


def add_config(files: Files, section: str, line: str) -> None:
    """Append a field line (``name: type = default  # comment``) to config.py's ``section`` dataclass."""
    text = files[CONFIG]
    start = text.index(f"class {section}:")
    end = text.find("\n\n\n", start)
    files[CONFIG] = text[:end] + f"\n    {line}" + text[end:]
