#!/usr/bin/env python3
"""E2: Full Alibaba OpenB trace replay (≥8000 tasks). R2-C6, R4-C1.

Fix A: retains primary frag_partial_over_free (= fragmentation_rate) and also
emits absolute stranded / empty-free / stranded-over-capacity so that 100%
ratio at saturation is not misread as a broken FGD/BFE baseline.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import NODE_CSV_GPU, OPENB_DEFAULT, PROCESSED, RAW, WORKLOADS, write_csv, write_json
from simulator import SchedulerSimulator, load_cluster_nodes
from workload_generator import load_alibaba_trace, save_workload_csv


POLICIES = [
    ("proposed", "our_optimized"),
    ("FGD", "FGD"),
    ("BFE", "BFE"),
    ("default_kube", "default"),
]


def main():
    if not OPENB_DEFAULT.exists():
        raise FileNotFoundError(f"Missing OpenB trace: {OPENB_DEFAULT}")
    pods = load_alibaba_trace(OPENB_DEFAULT)  # full ~8152
    if len(pods) < 8000:
        raise RuntimeError(f"Need ≥8000 tasks, got {len(pods)}")
    save_workload_csv(pods, WORKLOADS / "openb_subset_ge8000.csv")
    write_json(RAW / "E2_openb_meta.json", {
        "n_tasks": len(pods),
        "source": str(OPENB_DEFAULT),
        "fix_a_note": (
            "fragmentation_rate == frag_partial_over_free; at saturation "
            "empty_node_free_gpus==0 makes the ratio 100% for packing policies. "
            "Interpret with stranded_free_gpus and frag_stranded_over_capacity."
        ),
    })

    nodes = load_cluster_nodes(NODE_CSV_GPU)
    rows = []
    for label, policy in POLICIES:
        print(f"E2 running {label} on {len(pods)} pods...")
        sim = SchedulerSimulator(nodes, policy=policy)
        res = sim.run(pods)
        row = {
            "scheduler": label,
            "n_tasks": len(pods),
            "fragmentation_rate": res["fragmentation_rate"],
            "frag_partial_over_free": res["frag_partial_over_free"],
            "stranded_free_gpus": res["stranded_free_gpus"],
            "empty_node_free_gpus": res["empty_node_free_gpus"],
            "total_free_gpus": res["total_free_gpus"],
            "frag_stranded_over_capacity": res["frag_stranded_over_capacity"],
            "saturation_degenerate": res["saturation_degenerate"],
            "gpu_utilization": res["gpu_utilization"],
            "active_nodes": res["active_nodes"],
            "scheduling_latency_ms": res["scheduling_time_ms"],
            "pods_scheduled_pct": round(res["pods_scheduled_pct"], 2),
            "gpu_pods_scheduled_pct": round(res["gpu_pods_scheduled_pct"], 2),
            "load_balance_score": res["load_balance_score"],
        }
        rows.append(row)
        print(
            f"  frag={res['fragmentation_rate']} "
            f"stranded={res['stranded_free_gpus']} empty_free={res['empty_node_free_gpus']} "
            f"stranded/cap={res['frag_stranded_over_capacity']}% "
            f"util={res['gpu_utilization']} sched={row['pods_scheduled_pct']} "
            f"sat_deg={res['saturation_degenerate']}"
        )

    write_csv(RAW / "E2_openb_raw.csv", rows)
    write_csv(PROCESSED / "E2_openb_replay.csv", rows)
    print("E2 done.")


if __name__ == "__main__":
    main()
