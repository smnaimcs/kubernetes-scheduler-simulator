#!/usr/bin/env python3
"""E3: Ablation study (R4-C2, R1-C5)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import NODE_CSV_GPU, PROCESSED, RAW, write_csv
from simulator import SchedulerSimulator, load_cluster_nodes
from workload_generator import generate_synthetic_workload


VARIANTS = [
    ("a", "BP", "Bin-packing alone"),
    ("b", "BP_LA", "Bin-packing + look-ahead"),
    ("c", "BP_Tier", "Bin-packing + tier-matching"),
    ("d", "our_optimized", "Full stack (proposed)"),
    ("e", "NaiveBP", "Naive bin-packing baseline"),
]


def main():
    nodes = load_cluster_nodes(NODE_CSV_GPU)
    pods = generate_synthetic_workload(seed=42, num_pods=500)
    results = {}
    rows = []
    for tag, policy, name in VARIANTS:
        sim = SchedulerSimulator(nodes, policy=policy)
        res = sim.run(pods)
        results[tag] = res
        rows.append({
            "variant": tag,
            "policy": policy,
            "name": name,
            "fragmentation_rate": res["fragmentation_rate"],
            "gpu_utilization": res["gpu_utilization"],
            "active_nodes": res["active_nodes"],
            "scheduling_latency_ms": res["scheduling_time_ms"],
        })

    frag_a = results["a"]["fragmentation_rate"]
    frag_e = results["e"]["fragmentation_rate"]
    for row in rows:
        frag = row["fragmentation_rate"]
        row["frag_reduction_vs_a_pct"] = (
            round((frag_a - frag) / frag_a * 100.0, 2) if frag_a > 0 else 0.0
        )
        row["frag_reduction_vs_e_pct"] = (
            round((frag_e - frag) / frag_e * 100.0, 2) if frag_e > 0 else 0.0
        )

    write_csv(RAW / "E3_ablation_raw.csv", rows)
    write_csv(PROCESSED / "E3_ablation.csv", rows)
    print("E3 done:")
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
