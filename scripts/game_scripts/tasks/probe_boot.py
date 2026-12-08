"""Starts a probe inside a game workspace, before any game code is imported: reads the grader's nonce and the folders
of third-party packages from stdin, and puts the workspace's ``src`` on ``sys.path`` after the standard library but
ahead of every installed package, so an installed copy of the game is never the one measured."""

import json
import sys


def start() -> str:
    """The nonce that marks the probe's result line."""
    nonce = sys.stdin.readline().strip()
    site = json.loads(sys.stdin.readline() or "[]")
    installed = next((i for i, p in enumerate(sys.path) if p.endswith(("site-packages", "dist-packages"))), None)
    sys.path.insert(len(sys.path) if installed is None else installed, "src")
    sys.path.extend(site)
    return nonce
