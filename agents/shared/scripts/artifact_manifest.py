#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deterministic SHA-256 manifest for an artifact directory.

Usage:
  python artifact_manifest.py create DIR [--out FILE]
  python artifact_manifest.py verify DIR [--manifest FILE]
Defaults to DIR/artifact-manifest.json. Manifest itself is excluded.
No source files are changed by verify.
"""
import argparse, hashlib, json, os, sys
from pathlib import Path

NAME = "artifact-manifest.json"


def files_under(root, skip):
    out = []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        if rel in skip or rel == NAME or p.name.endswith(".pyc") or "__pycache__" in p.parts:
            continue
        out.append((rel, p))
    return out


def digest(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def is_under(path, root):
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def build(root, manifest=None):
    skip = set()
    if manifest is not None and is_under(manifest, root):
        skip.add(manifest.relative_to(root).as_posix())
    entries = [{"path": rel, "size": p.stat().st_size, "sha256": digest(p)} for rel, p in files_under(root, skip)]
    return {"schema": 1, "root_name": root.name, "entries": entries}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["create", "verify"])
    ap.add_argument("directory")
    ap.add_argument("--manifest", default=None)
    a = ap.parse_args()
    root = Path(a.directory).resolve()
    mf = Path(a.manifest).resolve() if a.manifest else root / NAME
    if a.action == "create":
        data = build(root, mf)
        with open(mf, "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
        print("manifest", mf, "files", len(data["entries"]));
        return 0
    data = json.loads(mf.read_text(encoding="utf-8"))
    listed = {x["path"] for x in data["entries"]}
    actual = {rel for rel, _ in files_under(root, {mf.relative_to(root).as_posix() if is_under(mf, root) else ""})}
    bad = []
    for x in data["entries"]:
        p = root / x["path"]
        if not p.is_file(): bad.append((x["path"], "missing")); continue
        if p.stat().st_size != x["size"] or digest(p) != x["sha256"]: bad.append((x["path"], "changed"))
    for x in sorted(actual - listed): bad.append((x, "unlisted"))
    for p, why in bad: print("BAD", why, p)
    print("manifest verify:", "OK" if not bad else "FAIL", "listed", len(listed), "actual", len(actual))
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
