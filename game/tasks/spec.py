"""A task: the request an agent sees, the changes it asks for, and the fingerprint the edited game "
"must match."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from typing import Any

SPEC_VERSION = 1


@dataclass(frozen=True)
class TaskSpec:
    id: str
    prompt: str
    changes: list[dict[str, Any]]  # [{"variant": "damage.wolf_bite", "params": {...}}, ...]
    expected: dict[str, Any]  # fingerprint key -> value (see tasks.probes)
    deselect: list[str] = field(
        default_factory=list
    )  # game tests the change invalidates, left out of the grade
    version: int = SPEC_VERSION

    def to_json(self) -> str:
        return json.dumps(asdict(self), sort_keys=True)

    @classmethod
    def from_any(cls, data: str | dict[str, Any]) -> TaskSpec:
        """A spec from its JSON text, its dict, or a dataset row holding either under ``task``."""
        obj = json.loads(data) if isinstance(data, str) else data
        if "task" in obj and "expected" not in obj:
            return cls.from_any(obj["task"])
        if obj.get("version") != SPEC_VERSION:
            raise ValueError(
                f"task spec version {obj.get('version')!r}; this verifier reads {SPEC_VERSION}"
            )
        return cls(**obj)
