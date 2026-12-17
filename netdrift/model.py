"""Device intent as a flat map from path to value, plus a three way merge and drift report.

A nested configuration is flattened to paths such as "interfaces/eth0/mtu". Lists and
scalars are leaf values. A missing path means the setting is absent.
"""
from __future__ import annotations

from typing import Dict, List, Tuple

Config = Dict[str, object]
_ABSENT = object()


def flatten(tree: dict, prefix: str = "") -> Config:
    out: Config = {}
    for key, value in tree.items():
        if "/" in key:
            raise ValueError(f"key may not contain '/': {key}")
        path = f"{prefix}/{key}" if prefix else key
        if isinstance(value, dict) and value:
            out.update(flatten(value, path))
        else:
            out[path] = value
    return out


def unflatten(flat: Config) -> dict:
    tree: dict = {}
    for path in sorted(flat):
        parts = path.split("/")
        node = tree
        for part in parts[:-1]:
            nxt = node.setdefault(part, {})
            if not isinstance(nxt, dict):
                raise ValueError(f"{path} sits below a leaf value")
            node = nxt
        if isinstance(node.get(parts[-1]), dict):
            raise ValueError(f"{path} hides a subtree")
        node[parts[-1]] = flat[path]
    return tree


def merge3(base: Config, ours: Config, theirs: Config) -> Tuple[Config, List[dict]]:
    """Merge two branches that both started from `base`. Conflicting paths keep the base value."""
    merged: Config = {}
    conflicts: List[dict] = []
    for path in sorted(set(base) | set(ours) | set(theirs)):
        b, o, t = base.get(path, _ABSENT), ours.get(path, _ABSENT), theirs.get(path, _ABSENT)
        if o == t:
            chosen = o
        elif o == b:
            chosen = t
        elif t == b:
            chosen = o
        else:
            conflicts.append({"path": path, "base": _show(b), "ours": _show(o), "theirs": _show(t)})
            chosen = b
        if chosen is not _ABSENT:
            merged[path] = chosen
    return merged, conflicts


def drift(intended: Config, actual: Config) -> List[dict]:
    """What a device reports compared with what it should have."""
    report = []
    for path in sorted(set(intended) | set(actual)):
        i, a = intended.get(path, _ABSENT), actual.get(path, _ABSENT)
        if i == a:
            continue
        kind = "missing" if a is _ABSENT else "unexpected" if i is _ABSENT else "changed"
        report.append({"path": path, "kind": kind, "intended": _show(i), "actual": _show(a)})
    return report


def _show(value):
    return None if value is _ABSENT else value
