"""The sprite bank: per task, the sheets of its solved rollouts, which the sprite judges draw references from.

On disk a bank is ``index.jsonl`` (one sheet per line, in the order added) beside
``sheets/<task_id>/<digest>.png``."""

from __future__ import annotations

import hashlib
import json
import random
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

INDEX_FILE = "index.jsonl"


def sheet_digest(sheet: bytes) -> str:
    """A sheet's identity in a bank: one PNG is held once."""
    return hashlib.sha1(sheet).hexdigest()[:16]


@dataclass(frozen=True)
class BankSheet:
    """One solved rollout's sheet (``rows_text`` and PNG, as a ``Drawing`` holds them): its task, the train step that
    added it and its index in its group."""

    task_id: str
    step: int
    member: int
    rows: str
    sheet: bytes

    @property
    def digest(self) -> str:
        return sheet_digest(self.sheet)


class SpriteBank:
    """Sheets by task id, each task's in the order added; a sheet the task already holds (by its PNG) is not added
    again."""

    def __init__(self, sheets: Iterable[BankSheet] = ()) -> None:
        self._by_task: dict[str, list[BankSheet]] = {}
        self._held: set[tuple[str, str]] = set()  # (task id, digest)
        self.add(sheets)

    def __len__(self) -> int:
        return len(self._held)

    def sheets(self, task_id: str | None = None) -> list[BankSheet]:
        """``task_id``'s sheets in the order added, or every task's."""
        if task_id is not None:
            return list(self._by_task.get(task_id, ()))
        return [sheet for sheets in self._by_task.values() for sheet in sheets]

    def add(self, sheets: Iterable[BankSheet]) -> list[BankSheet]:
        """Adds each sheet the bank does not hold yet and returns those."""
        added = []
        for sheet in sheets:
            if (sheet.task_id, sheet.digest) not in self._held:
                self._held.add((sheet.task_id, sheet.digest))
                self._by_task.setdefault(sheet.task_id, []).append(sheet)
                added.append(sheet)
        return added

    def references(self, task_id: str, k: int, rng: random.Random, exclude: set[str]) -> list[BankSheet]:
        """Up to ``k`` distinct sheets of ``task_id`` whose digests are not in ``exclude``, drawn without replacement
        with weight 1, 2, 3, ... in the order added, so later sheets are likelier."""
        pool = [sheet for sheet in self._by_task.get(task_id, ()) if sheet.digest not in exclude]
        weights = list(range(1, len(pool) + 1))
        picked = []
        while pool and len(picked) < k:
            i = rng.choices(range(len(pool)), weights=weights)[0]
            picked.append(pool.pop(i))
            weights.pop(i)
        return picked

    @staticmethod
    def save(root: Path, sheets: Iterable[BankSheet], *, replace: bool = False) -> None:
        """Appends ``sheets`` to the bank at ``root`` (``replace``: writes its index anew with only them), PNGs first,
        so the index never names a missing file."""
        lines = []
        for sheet in sheets:
            path = Path("sheets") / sheet.task_id / f"{sheet.digest}.png"
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_bytes(sheet.sheet)
            entry = {"task_id": sheet.task_id, "step": sheet.step, "member": sheet.member}
            lines.append(json.dumps({**entry, "rows": sheet.rows, "sheet": str(path)}) + "\n")
        if lines or replace:
            root.mkdir(parents=True, exist_ok=True)
            with (root / INDEX_FILE).open("w" if replace else "a") as index:
                index.writelines(lines)

    @classmethod
    def load(cls, root: Path, before_step: int | None = None) -> SpriteBank:
        """The bank at ``root`` (empty if it has no index), only the sheets added before ``before_step`` if given."""
        index = root / INDEX_FILE
        if not index.exists():
            return cls()
        entries = [json.loads(line) for line in index.read_text().splitlines() if line.strip()]
        kept = [e for e in entries if before_step is None or e["step"] < before_step]
        return cls(
            BankSheet(e["task_id"], e["step"], e["member"], e["rows"], (root / e["sheet"]).read_bytes()) for e in kept
        )
