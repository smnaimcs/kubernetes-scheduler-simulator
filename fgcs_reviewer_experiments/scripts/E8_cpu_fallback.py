#!/usr/bin/env python3
"""E8: CPU-only fallback when CPU-only capacity is exceeded (R1-C4)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import NODE_CSV_ALL, PROCESSED, RAW, write_csv, write_json
from simulator import SchedulerSimulator, load_cluster_nodes
from workload_generator import generate_cpu_heavy_workload, save_workload_csv
from common import WORKLOADS


def main():
    # Include CPU-only nodes so fallback onto GPU nodes is meaningful
    nodes = load_cluster_nodes(NODE_CSV_ALL, include_cpu_only=True)
    n_cpu_nodes = sum(1 for n in nodes if n.gpu_total == 0)
    n_gpu_nodes = sum(1 for n in nodes if n.gpu_total > 0)
    pods = generate_cpu_heavy_workload(seed=42, num_pods=800, cpu_ratio=0.75)
    save_workload_csv(pods, WORKLOADS / "E8_cpu_heavy.csv")

    sim = SchedulerSimulator(nodes, policy="our_optimized", record_decisions=True)
    res = sim.run(pods)

    events = sim.cpu_on_gpu_events
    rows = []
    for e in events:
        rows.append({
            "pod": e["pod"],
            "node": e["node"],
            "node_gpu_total": e["node_gpu_total"],
            "score": round(e["score"], 6),
            "implied_penalty_vs_cpu_node_bonus": e["implied_penalty_vs_cpu_node_bonus"],
            "landed_on_gpu_node": True,
        })

    summary = {
        "n_cpu_only_nodes": n_cpu_nodes,
        "n_gpu_nodes": n_gpu_nodes,
        "n_cpu_pods": sum(1 for p in pods if p["num_gpu"] == 0),
        "cpu_pods_on_gpu_nodes": len(events),
        "cpu_pods_on_gpu_pct": round(100.0 * len(events) / max(1, sum(1 for p in pods if p["num_gpu"] == 0)), 2),
        "soft_bonus_cpu_only_node": 1.5,
        "implied_relative_penalty_on_gpu_node": round(1.0 / 1.5, 4),
        "fragmentation_rate": res["fragmentation_rate"],
        "pods_scheduled_pct": round(res["pods_scheduled_pct"], 2),
    }
    write_json(RAW / "E8_summary.json", summary)
    write_csv(RAW / "E8_cpu_fallback_events.csv", rows if rows else [{
        "pod": "", "node": "", "node_gpu_total": 0, "score": 0,
        "implied_penalty_vs_cpu_node_bonus": round(1 / 1.5, 4),
        "landed_on_gpu_node": False,
    }])
    # Processed: summary + aggregate
    processed = [{
        **summary,
        "note": "CPU pods prefer gpu_total==0 nodes via 1.5x soft bonus; overflow lands on GPU nodes.",
    }]
    write_csv(PROCESSED / "E8_cpu_fallback.csv", processed)
    print("E8 done:", summary)


if __name__ == "__main__":
    main()
