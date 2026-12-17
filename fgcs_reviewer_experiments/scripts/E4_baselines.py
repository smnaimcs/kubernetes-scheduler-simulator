#!/usr/bin/env python3
"""E4: Packing-based baselines (R1-C5, R4-C3)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import NODE_CSV_GPU, PROCESSED, RAW, SEEDS_DEFAULT, write_csv
from simulator import SchedulerSimulator, load_cluster_nodes, mean_std
from workload_generator import generate_synthetic_workload


BASELINES = [
    "BestFit",
    "GPU-Packing",
    "DotProduct",
    "FGD",
    "BFE",
    "NaiveBP",
    "default",
    "our_optimized",
]


def main():
    nodes = load_cluster_nodes(NODE_CSV_GPU)
    seeds = SEEDS_DEFAULT
    rows = []
    raw = []
    for b in BASELINES:
        frags, lats, gpus, nacts = [], [], [], []
        for seed in seeds:
            pods = generate_synthetic_workload(seed=seed, num_pods=500)
            sim = SchedulerSimulator(nodes, policy=b)
            res = sim.run(pods)
            frags.append(res["fragmentation_rate"])
            lats.append(res["scheduling_time_ms"])
            gpus.append(res["gpu_utilization"])
            nacts.append(res["active_nodes"])
            raw.append({
                "baseline": b, "seed": seed,
                "fragmentation_rate": res["fragmentation_rate"],
                "scheduling_latency_ms": res["scheduling_time_ms"],
                "gpu_utilization": res["gpu_utilization"],
                "active_nodes": res["active_nodes"],
            })
        fm, fs = mean_std(frags)
        lm, ls = mean_std(lats)
        gm, gs = mean_std(gpus)
        nm, ns = mean_std(nacts)
        rows.append({
            "baseline": b,
            "frag_mean": fm, "frag_std": fs,
            "latency_ms_mean": lm, "latency_ms_std": ls,
            "gpu_util_mean": gm, "gpu_util_std": gs,
            "active_nodes_mean": nm, "active_nodes_std": ns,
        })
        print(f"{b}: frag={fm}±{fs}")

    write_csv(RAW / "E4_baselines_raw.csv", raw)
    write_csv(PROCESSED / "E4_baselines.csv", rows)
    print("E4 done.")


if __name__ == "__main__":
    main()
