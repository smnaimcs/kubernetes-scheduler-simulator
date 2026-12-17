#!/usr/bin/env python3
"""Shared paths, I/O helpers, and cluster loading for FGCS reviewer experiments."""
from __future__ import annotations

import csv
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = Path(os.environ.get("REPO_ROOT", ROOT.parent)).resolve()
SCRIPTS = ROOT / "scripts"
CONFIGS = ROOT / "configs"
WORKLOADS = ROOT / "workloads"
RAW = ROOT / "results" / "raw"
PROCESSED = ROOT / "results" / "processed"
PLOTS = ROOT / "plots"
LOGS = ROOT / "logs"

# Prefer local_lib (vendored scientific stack) then system site-packages.
_local_lib = REPO_ROOT / "local_lib"
if _local_lib.exists() and str(_local_lib) not in sys.path:
    sys.path.insert(0, str(_local_lib))

for d in (WORKLOADS, RAW, PROCESSED, PLOTS, LOGS, CONFIGS):
    d.mkdir(parents=True, exist_ok=True)

NODE_CSV_GPU = REPO_ROOT / "data" / "csv" / "openb_node_list_gpu_node.csv"
NODE_CSV_ALL = REPO_ROOT / "data" / "csv" / "openb_node_list_all_node.csv"
OPENB_DEFAULT = REPO_ROOT / "data" / "csv" / "openb_pod_list_default.csv"
SIMON_BIN = REPO_ROOT / "bin" / "simon"

SEEDS_DEFAULT = [42, 7, 123, 2024, 999]


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("")
        return
    # Union of keys so later rows can add optional columns
    fieldnames: list[str] = []
    seen = set()
    for row in rows:
        for k in row.keys():
            if k not in seen:
                seen.add(k)
                fieldnames.append(k)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore", restval="")
        w.writeheader()
        w.writerows(rows)


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2)


def read_csv(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def savefig(fig, stem: str) -> None:
    """Save matplotlib figure as both PNG and PDF under plots/."""
    import matplotlib.pyplot as plt  # noqa: F401

    png = PLOTS / f"{stem}.png"
    pdf = PLOTS / f"{stem}.pdf"
    fig.savefig(png, dpi=200, bbox_inches="tight")
    fig.savefig(pdf, bbox_inches="tight")
    print(f"Wrote {png} and {pdf}")
