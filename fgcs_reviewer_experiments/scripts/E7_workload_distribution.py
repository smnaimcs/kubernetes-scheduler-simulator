#!/usr/bin/env python3
"""E7: Workload characterization (R4-C10)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import OPENB_DEFAULT, PROCESSED, RAW, WORKLOADS, write_csv
from workload_generator import (
    generate_synthetic_workload,
    gpu_request_distribution,
    load_alibaba_trace,
    save_workload_csv,
)


def main():
    syn = generate_synthetic_workload(seed=42, num_pods=500)
    save_workload_csv(syn, WORKLOADS / "E7_synthetic.csv")
    syn_dist = gpu_request_distribution(syn)
    for r in syn_dist:
        r["workload"] = "synthetic_500"

    if not OPENB_DEFAULT.exists():
        raise FileNotFoundError(OPENB_DEFAULT)
    openb = load_alibaba_trace(OPENB_DEFAULT)
    save_workload_csv(openb, WORKLOADS / "E7_openb_full.csv")
    openb_dist = gpu_request_distribution(openb)
    for r in openb_dist:
        r["workload"] = f"openb_{len(openb)}"

    rows = syn_dist + openb_dist
    # Reorder columns
    ordered = [
        {"workload": r["workload"], "gpu_request": r["gpu_request"],
         "count": r["count"], "pct": r["pct"]}
        for r in rows
    ]
    write_csv(RAW / "E7_workload_raw.csv", ordered)
    write_csv(PROCESSED / "E7_workload_distribution.csv", ordered)
    print("E7 done:")
    for r in ordered:
        print(r)


if __name__ == "__main__":
    main()
