#!/usr/bin/env python3
"""E2c / D3: latency normalization — total wall time / pods scheduled.

Separates throughput confound (fewer scheduled pods) from per-decision
scoring cost. Reports for OpenB (E2 policies) and synthetic E10 suite.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import NODE_CSV_GPU, OPENB_DEFAULT, PROCESSED, RAW, write_csv
from simulator import SchedulerSimulator, load_cluster_nodes
from workload_generator import generate_synthetic_workload, load_alibaba_trace


E2_POLICIES = [
    ("proposed", "our_optimized"),
    ("FGD", "FGD"),
    ("BFE", "BFE"),
    ("default_kube", "default"),
]

E10_POLICIES = [
    ("default", "default"),
    ("our_optimized", "our_optimized"),
    ("FGD", "FGD"),
    ("BestFit", "BestFit"),
]


def measure_precise(nodes, pods, policy: str, suite: str, label: str):
    import numpy as np

    sim = SchedulerSimulator(nodes, policy=policy)
    n_sched = 0
    for pod in pods:
        node = sim.place_one(pod)
        if node is not None:
            n_sched += 1
    wall_ms = sum(sim.per_pod_latency_ms)
    n_attempts = len(sim.per_pod_latency_ms)
    per_scheduled = (wall_ms / n_sched) if n_sched else 0.0
    per_attempt = (wall_ms / n_attempts) if n_attempts else 0.0
    arr = sim.per_pod_latency_ms
    return {
        "suite": suite,
        "scheduler": label,
        "n_pods_total": len(pods),
        "pods_scheduled": n_sched,
        "pods_rejected": len(pods) - n_sched,
        "wall_clock_total_ms": round(wall_ms, 3),
        "per_pod_latency_ms_over_scheduled": round(per_scheduled, 4),
        "per_pod_latency_ms_over_attempts": round(per_attempt, 4),
        "latency_p50_ms": round(float(np.percentile(arr, 50)), 4) if arr else 0.0,
        "latency_p95_ms": round(float(np.percentile(arr, 95)), 4) if arr else 0.0,
        "latency_p99_ms": round(float(np.percentile(arr, 99)), 4) if arr else 0.0,
        "gpu_utilization": round(
            (sum(n.gpu_used for n in sim.nodes) /
             max(sum(n.gpu_total for n in sim.nodes), 1)) * 100.0, 2
        ),
        "note": "SIMULATION-ONLY; per_pod_over_scheduled = wall / pods_scheduled",
    }


def main():
    nodes = load_cluster_nodes(NODE_CSV_GPU)
    rows = []

    print("E2c D3 — OpenB (E2 policies)...")
    pods_openb = load_alibaba_trace(OPENB_DEFAULT)
    for label, policy in E2_POLICIES:
        print(f"  {label}...")
        row = measure_precise(nodes, pods_openb, policy, "E2_OpenB", label)
        rows.append(row)
        print(
            f"    sched={row['pods_scheduled']} wall={row['wall_clock_total_ms']} "
            f"per_sched={row['per_pod_latency_ms_over_scheduled']} "
            f"per_att={row['per_pod_latency_ms_over_attempts']}"
        )

    print("E2c D3 — synthetic seed 42 (E10 policies)...")
    pods_syn = generate_synthetic_workload(seed=42, num_pods=500)
    for label, policy in E10_POLICIES:
        print(f"  {label}...")
        row = measure_precise(nodes, pods_syn, policy, "E10_synthetic_seed42", label)
        rows.append(row)
        print(
            f"    sched={row['pods_scheduled']} wall={row['wall_clock_total_ms']} "
            f"per_sched={row['per_pod_latency_ms_over_scheduled']} "
            f"per_att={row['per_pod_latency_ms_over_attempts']}"
        )

    write_csv(RAW / "E2c_latency_normalized_raw.csv", rows)
    write_csv(PROCESSED / "E2c_latency_normalized.csv", rows)
    print("E2c done.")


if __name__ == "__main__":
    main()
