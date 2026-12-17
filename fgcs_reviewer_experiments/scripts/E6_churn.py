#!/usr/bin/env python3
"""E6: Cluster churn / failures / arrival + look-ahead threshold (R1-C7, R2-C3, R4-C4/C7)."""
from __future__ import annotations

import copy
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import NODE_CSV_GPU, PROCESSED, RAW, write_csv, write_json
from simulator import SchedulerSimulator, frag_rate, load_cluster_nodes
from workload_generator import generate_synthetic_workload, generate_variable_arrival


def hotspot_distribution(sim):
    utils = []
    for n in sim.nodes:
        if n.failed or n.gpu_total <= 0:
            continue
        if n.gpu_used > 0 or n.cpu_used > 0:
            utils.append(round(n.gpu_used / n.gpu_total * 100.0, 2))
    if not utils:
        return {"n_hotspots_gt90": 0, "max_util": 0.0, "mean_util": 0.0}
    return {
        "n_hotspots_gt90": sum(1 for u in utils if u >= 90.0),
        "max_util": max(utils),
        "mean_util": round(sum(utils) / len(utils), 2),
    }


def run_churn(nodes, eviction_rate: float, n_fail: int, arrival: str, thresh: int):
    pods = generate_variable_arrival(seed=42, num_pods=500, pattern=arrival)
    sim = SchedulerSimulator(nodes, policy="our_optimized",
                             config_params={"lookahead_thresh": thresh})
    res0 = sim.run(pods)
    initial_frag = res0["fragmentation_rate"]

    # Evict pods
    allocated = [(n, p) for n in sim.nodes for p in list(n.pods)]
    random.seed(42)
    n_evict = int(len(allocated) * eviction_rate)
    for n, p in random.sample(allocated, n_evict) if n_evict else []:
        n.deallocate(p)
    post_evict_frag = frag_rate(sim.nodes)

    # Fail nodes mid-run
    gpu_nodes = [n for n in sim.nodes if n.gpu_total > 0 and not n.failed]
    random.seed(123)
    failed = random.sample(gpu_nodes, min(n_fail, len(gpu_nodes)))
    for n in failed:
        # Release pods on failed node (evacuate)
        for p in list(n.pods):
            n.deallocate(p)
        n.failed = True
    peak_frag = frag_rate(sim.nodes)

    # Recovery: re-schedule replacement wave
    replacements = generate_synthetic_workload(seed=999, num_pods=80)
    curve = [{"t": 0, "frag": peak_frag}]
    t0 = time.time()
    restore_t = None
    target = initial_frag * 1.10 + 0.5  # within 10% of initial (+slack)
    for i, pod in enumerate(replacements):
        sim.place_one(pod)
        fr = frag_rate(sim.nodes)
        curve.append({"t": i + 1, "frag": round(fr, 2)})
        if restore_t is None and fr <= target:
            restore_t = (time.time() - t0) * 1000.0
    if restore_t is None:
        restore_t = (time.time() - t0) * 1000.0
    final_frag = frag_rate(sim.nodes)
    hs = hotspot_distribution(sim)

    return {
        "eviction_pct": int(eviction_rate * 100),
        "nodes_failed": n_fail,
        "arrival": arrival,
        "lookahead_thresh": thresh,
        "initial_frag": round(initial_frag, 2),
        "post_eviction_frag": round(post_evict_frag, 2),
        "peak_frag_after_failure": round(peak_frag, 2),
        "final_frag": round(final_frag, 2),
        "time_to_restore_ms": round(restore_t, 2),
        "n_hotspots_gt90": hs["n_hotspots_gt90"],
        "max_node_util": hs["max_util"],
        "mean_node_util": hs["mean_util"],
    }, curve


def main():
    nodes = load_cluster_nodes(NODE_CSV_GPU)
    rows = []
    curves = {}

    # Eviction sweep with Poisson arrivals
    for rate in [0.05, 0.10, 0.20]:
        for n_fail in [1, 2, 3]:
            row, curve = run_churn(nodes, rate, n_fail, "poisson", thresh=4)
            rows.append(row)
            key = f"evict{int(rate*100)}_fail{n_fail}_th4"
            curves[key] = curve
            print(key, row["peak_frag_after_failure"], row["time_to_restore_ms"])

    # Look-ahead threshold 2 vs 4
    for thresh in [2, 4]:
        row, curve = run_churn(nodes, 0.10, 2, "poisson", thresh=thresh)
        row["experiment"] = f"lookahead_thresh_{thresh}"
        rows.append(row)
        curves[f"lookahead_{thresh}"] = curve

    # Arrival pattern comparison (no failures)
    for pattern in ["uniform", "poisson", "bursty"]:
        row, curve = run_churn(nodes, 0.10, 1, pattern, thresh=4)
        row["experiment"] = f"arrival_{pattern}"
        rows.append(row)

    # Ensure every row has the optional experiment tag
    for row in rows:
        row.setdefault("experiment", "churn_sweep")

    write_csv(RAW / "E6_churn_raw.csv", rows)
    write_csv(PROCESSED / "E6_churn.csv", rows)
    write_json(RAW / "E6_recovery_curves.json", curves)
    print("E6 done.")


if __name__ == "__main__":
    main()
