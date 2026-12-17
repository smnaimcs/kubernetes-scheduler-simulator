#!/usr/bin/env python3
"""E5: Weight / ceiling / penalty sensitivity (R1-C6, R4-C6)."""
from __future__ import annotations

import itertools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import NODE_CSV_GPU, PROCESSED, RAW, write_csv
from simulator import SchedulerSimulator, load_cluster_nodes
from workload_generator import generate_synthetic_workload


def main():
    nodes = load_cluster_nodes(NODE_CSV_GPU)
    pods = generate_synthetic_workload(seed=42, num_pods=500)
    rows = []

    # 3x3 weight grid around (0.50, 0.30, 0.20) with ±0.10 on GPU/CPU, mem = 1 - gpu - cpu
    gpu_vals = [0.40, 0.50, 0.60]
    cpu_vals = [0.20, 0.30, 0.40]
    for wg, wc in itertools.product(gpu_vals, cpu_vals):
        wm = round(1.0 - wg - wc, 2)
        if wm < 0.05 or wm > 0.50:
            continue
        cfg = {"w_gpu": wg, "w_cpu": wc, "w_mem": wm}
        sim = SchedulerSimulator(nodes, policy="our_optimized", config_params=cfg)
        res = sim.run(pods)
        rows.append({
            "parameter_type": "weight",
            "setting": f"({wg:.2f},{wc:.2f},{wm:.2f})",
            "w_gpu": wg, "w_cpu": wc, "w_mem": wm,
            "ceiling": 0.85, "penalty": 0.40,
            "frag_rate": res["fragmentation_rate"],
            "gpu_utilization": res["gpu_utilization"],
            "active_nodes": res["active_nodes"],
            "latency_ms": res["scheduling_time_ms"],
        })

    for c in [0.80, 0.85, 0.90]:
        sim = SchedulerSimulator(nodes, policy="our_optimized", config_params={"ceiling": c})
        res = sim.run(pods)
        rows.append({
            "parameter_type": "ceiling",
            "setting": f"{int(c*100)}%",
            "w_gpu": 0.50, "w_cpu": 0.30, "w_mem": 0.20,
            "ceiling": c, "penalty": 0.40,
            "frag_rate": res["fragmentation_rate"],
            "gpu_utilization": res["gpu_utilization"],
            "active_nodes": res["active_nodes"],
            "latency_ms": res["scheduling_time_ms"],
        })

    for p in [0.30, 0.40, 0.50]:
        sim = SchedulerSimulator(nodes, policy="our_optimized", config_params={"ceiling_penalty": p})
        res = sim.run(pods)
        rows.append({
            "parameter_type": "penalty",
            "setting": f"{p:.2f}",
            "w_gpu": 0.50, "w_cpu": 0.30, "w_mem": 0.20,
            "ceiling": 0.85, "penalty": p,
            "frag_rate": res["fragmentation_rate"],
            "gpu_utilization": res["gpu_utilization"],
            "active_nodes": res["active_nodes"],
            "latency_ms": res["scheduling_time_ms"],
        })

    write_csv(RAW / "E5_sensitivity_raw.csv", rows)
    write_csv(PROCESSED / "E5_weight_sensitivity.csv", rows)
    print(f"E5 done: {len(rows)} configs")


if __name__ == "__main__":
    main()
