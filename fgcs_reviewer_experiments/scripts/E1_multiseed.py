#!/usr/bin/env python3
"""E1: Multi-seed evaluation (R1-C1, R2-C2/C7, R4-C1)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import NODE_CSV_GPU, PROCESSED, RAW, SEEDS_DEFAULT, write_csv, write_json
from simulator import SchedulerSimulator, load_cluster_nodes, mean_std
from workload_generator import generate_synthetic_workload, save_workload_csv


def main():
    nodes = load_cluster_nodes(NODE_CSV_GPU)
    seeds = SEEDS_DEFAULT
    policies = ["default", "our_optimized"]
    rows = []
    raw_rows = []

    metrics_acc = {
        p: {"frag": [], "lat": [], "gpu": [], "nodes": []} for p in policies
    }

    for seed in seeds:
        pods = generate_synthetic_workload(seed=seed, num_pods=500)
        save_workload_csv(pods, WORKLOADS_PATH(seed))
        for policy in policies:
            sim = SchedulerSimulator(nodes, policy=policy)
            res = sim.run(pods)
            raw_rows.append({
                "seed": seed, "policy": policy,
                "fragmentation_rate": res["fragmentation_rate"],
                "scheduling_latency_ms": res["scheduling_time_ms"],
                "gpu_utilization": res["gpu_utilization"],
                "node_consolidation": res["active_nodes"],
                "pods_scheduled_pct": round(res["pods_scheduled_pct"], 2),
            })
            metrics_acc[policy]["frag"].append(res["fragmentation_rate"])
            metrics_acc[policy]["lat"].append(res["scheduling_time_ms"])
            metrics_acc[policy]["gpu"].append(res["gpu_utilization"])
            metrics_acc[policy]["nodes"].append(res["active_nodes"])

    write_csv(RAW / "E1_multiseed_raw.csv", raw_rows)

    for policy in policies:
        fm, fs = mean_std(metrics_acc[policy]["frag"])
        lm, ls = mean_std(metrics_acc[policy]["lat"])
        gm, gs = mean_std(metrics_acc[policy]["gpu"])
        nm, ns = mean_std(metrics_acc[policy]["nodes"])
        rows.append({
            "policy": policy,
            "n_seeds": len(seeds),
            "frag_mean": fm, "frag_std": fs,
            "latency_ms_mean": lm, "latency_ms_std": ls,
            "gpu_util_mean": gm, "gpu_util_std": gs,
            "active_nodes_mean": nm, "active_nodes_std": ns,
        })

    # Also emit per-seed paired view for boxplots
    paired = []
    by_seed = {}
    for r in raw_rows:
        by_seed.setdefault(r["seed"], {})[r["policy"]] = r
    for seed, d in by_seed.items():
        paired.append({
            "seed": seed,
            "default_frag": d["default"]["fragmentation_rate"],
            "opt_frag": d["our_optimized"]["fragmentation_rate"],
            "default_latency_ms": d["default"]["scheduling_latency_ms"],
            "opt_latency_ms": d["our_optimized"]["scheduling_latency_ms"],
            "default_gpu_util": d["default"]["gpu_utilization"],
            "opt_gpu_util": d["our_optimized"]["gpu_utilization"],
            "default_active_nodes": d["default"]["node_consolidation"],
            "opt_active_nodes": d["our_optimized"]["node_consolidation"],
        })

    write_csv(PROCESSED / "E1_multiseed.csv", paired)
    write_csv(PROCESSED / "E1_multiseed_summary.csv", rows)
    write_json(PROCESSED / "E1_summary.json", {"seeds": seeds, "summary": rows})
    print("E1 done:", rows)


def WORKLOADS_PATH(seed):
    from common import WORKLOADS
    return WORKLOADS / f"syn_seed{seed}.csv"


if __name__ == "__main__":
    main()
