#!/usr/bin/env python3
"""E2b: OpenB throughput / rejection-reason accounting (Fix A companion).

Also runs diagnostics D1 (GPU-only weights) and D2 (tier matching off)
to test whether the proposed scheduler's OpenB throughput loss is
CPU/memory-driven, tier-driven, or intrinsic to consolidation-first packing.
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import NODE_CSV_GPU, OPENB_DEFAULT, PROCESSED, RAW, write_csv
from simulator import SchedulerSimulator, frag_metrics, load_cluster_nodes
from workload_generator import load_alibaba_trace


# (label, policy, config_params or None, diagnostic_tag)
RUNS = [
    ("proposed", "our_optimized", None, "baseline"),
    ("FGD", "FGD", None, "baseline"),
    ("BFE", "BFE", None, "baseline"),
    ("default_kube", "default", None, "baseline"),
    # D1: full stack with GPU-only composite weights (CPU/Mem = 0)
    (
        "proposed_D1_gpu_only_weights",
        "our_optimized",
        {"w_gpu": 1.0, "w_cpu": 0.0, "w_mem": 0.0},
        "D1",
    ),
    # D2: full stack minus tier-matching
    (
        "proposed_D2_no_tier",
        "our_optimized",
        {"disable_tier": True},
        "D2",
    ),
]


def classify_reject(sim: SchedulerSimulator, pod: dict) -> str:
    """Ceiling never hard-rejects; only can_fit failures reach here."""
    alive = [n for n in sim.nodes if not n.failed]
    gpu_ok = [n for n in alive if n.gpu_free >= pod["num_gpu"]] if pod["num_gpu"] > 0 else alive
    cpu_ok = [n for n in alive if n.cpu_free >= pod["cpu_milli"]]
    mem_ok = [n for n in alive if n.memory_free >= pod["memory_mib"]]
    gpu_cpu = [n for n in alive if n.gpu_free >= pod["num_gpu"] and n.cpu_free >= pod["cpu_milli"]]
    gpu_mem = [n for n in alive if n.gpu_free >= pod["num_gpu"] and n.memory_free >= pod["memory_mib"]]
    if pod["num_gpu"] > 0 and not gpu_ok:
        return "no_gpu_fit"
    if not cpu_ok:
        return "no_cpu_fit"
    if not mem_ok:
        return "no_mem_fit"
    if pod["num_gpu"] > 0 and not gpu_cpu:
        return "gpu_cpu_joint"
    if pod["num_gpu"] > 0 and not gpu_mem:
        return "gpu_mem_joint"
    return "gpu_cpu_mem_joint"


def run_policy(nodes, pods, policy: str, config_params=None):
    sim = SchedulerSimulator(nodes, policy=policy, config_params=config_params or {})
    reasons = Counter()
    scheduled = 0
    peak_util = 0.0
    util_samples = []

    total_cap = sum(n.gpu_total for n in sim.nodes if not n.failed)
    for pod in pods:
        feasible = [n for n in sim.nodes if n.can_fit(pod)]
        if not feasible:
            reasons[classify_reject(sim, pod)] += 1
        else:
            sim.place_one(pod)
            scheduled += 1
        used = sum(n.gpu_used for n in sim.nodes if not n.failed)
        util = (used / total_cap * 100.0) if total_cap else 0.0
        util_samples.append(util)
        if util > peak_util:
            peak_util = util

    rejected = sum(reasons.values())
    dom = "none" if rejected == 0 else reasons.most_common(1)[0][0]
    mean_util = sum(util_samples) / len(util_samples) if util_samples else 0.0
    final_used = sum(n.gpu_used for n in sim.nodes if not n.failed)
    final_util = (final_used / total_cap * 100.0) if total_cap else 0.0
    fm = frag_metrics(sim.nodes)
    wall_ms = sum(sim.per_pod_latency_ms)

    return {
        "scheduler": None,
        "diagnostic": None,
        "pods_total": len(pods),
        "pods_scheduled": scheduled,
        "pods_rejected": rejected,
        "pods_scheduled_pct": round(100.0 * scheduled / len(pods), 2) if pods else 0.0,
        "rejection_reason_primary": dom,
        "rej_no_gpu_fit": reasons.get("no_gpu_fit", 0),
        "rej_no_cpu_fit": reasons.get("no_cpu_fit", 0),
        "rej_no_mem_fit": reasons.get("no_mem_fit", 0),
        "rej_gpu_cpu_joint": reasons.get("gpu_cpu_joint", 0),
        "rej_gpu_mem_joint": reasons.get("gpu_mem_joint", 0),
        "rej_gpu_cpu_mem_joint": reasons.get("gpu_cpu_mem_joint", 0),
        "rej_ceiling_hard": 0,
        "rej_score_zero": 0,
        "peak_gpu_util": round(peak_util, 2),
        "mean_gpu_util": round(mean_util, 2),
        "final_gpu_util": round(final_util, 2),
        "fragmentation_rate": fm["frag_partial_over_free"],
        "stranded_free_gpus": fm["stranded_free_gpus"],
        "empty_node_free_gpus": fm["empty_node_free_gpus"],
        "frag_stranded_over_capacity": fm["frag_stranded_over_capacity"],
        "saturation_degenerate": fm["saturation_degenerate"],
        "wall_clock_total_ms": round(wall_ms, 3),
        "per_pod_latency_ms": round(wall_ms / scheduled, 4) if scheduled else 0.0,
        "config": str(config_params or {}),
    }


def main():
    if not OPENB_DEFAULT.exists():
        raise FileNotFoundError(f"Missing OpenB trace: {OPENB_DEFAULT}")
    pods = load_alibaba_trace(OPENB_DEFAULT)
    nodes = load_cluster_nodes(NODE_CSV_GPU)
    rows = []
    for label, policy, cfg, tag in RUNS:
        print(f"E2b running {label} ({tag})...")
        row = run_policy(nodes, pods, policy, cfg)
        row["scheduler"] = label
        row["diagnostic"] = tag
        rows.append(row)
        print(
            f"  scheduled={row['pods_scheduled']}/{row['pods_total']} "
            f"({row['pods_scheduled_pct']}%) rejected={row['pods_rejected']} "
            f"primary={row['rejection_reason_primary']} "
            f"frag={row['fragmentation_rate']} stranded={row['stranded_free_gpus']} "
            f"util={row['final_gpu_util']} per_pod_ms={row['per_pod_latency_ms']}"
        )

    write_csv(RAW / "E2b_throughput_raw.csv", rows)
    write_csv(PROCESSED / "E2b_throughput.csv", rows)
    print("E2b done (baseline + D1 + D2).")


if __name__ == "__main__":
    main()
