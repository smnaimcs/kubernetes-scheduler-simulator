#!/usr/bin/env python3
"""E10: Per-pod scheduling latency distribution — simulation-only (R4-C5)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import NODE_CSV_GPU, PROCESSED, RAW, write_csv, write_json
from simulator import SchedulerSimulator, load_cluster_nodes
from workload_generator import generate_synthetic_workload
import numpy as np


def main():
    nodes = load_cluster_nodes(NODE_CSV_GPU)
    pods = generate_synthetic_workload(seed=42, num_pods=500)
    rows = []
    for policy in ["default", "our_optimized", "FGD", "BestFit"]:
        sim = SchedulerSimulator(nodes, policy=policy)
        res = sim.run(pods)
        lats = sim.per_pod_latency_ms
        rows.append({
            "policy": policy,
            "n_pods": len(lats),
            "latency_p50_ms": round(float(np.percentile(lats, 50)), 4),
            "latency_p95_ms": round(float(np.percentile(lats, 95)), 4),
            "latency_p99_ms": round(float(np.percentile(lats, 99)), 4),
            "latency_mean_ms": round(float(np.mean(lats)), 4),
            "wall_clock_total_ms": res["scheduling_time_ms"],
            "label": "SIMULATION-ONLY (pure-Python score loop; not production kube-scheduler latency)",
        })
        # Dump raw latencies for CDF if needed
        write_json(RAW / f"E10_latencies_{policy}.json", {
            "policy": policy,
            "per_pod_latency_ms": lats,
            "label": "simulation-only",
        })
        print(rows[-1])

    write_csv(RAW / "E10_latency_raw.csv", rows)
    write_csv(PROCESSED / "E10_latency.csv", rows)
    print("E10 done.")


if __name__ == "__main__":
    main()
