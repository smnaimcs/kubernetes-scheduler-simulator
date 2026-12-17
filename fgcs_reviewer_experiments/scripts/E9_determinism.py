#!/usr/bin/env python3
"""E9: Determinism and node-name ordering effects (R1-C3)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import NODE_CSV_GPU, PROCESSED, RAW, write_csv, write_json
from simulator import SchedulerSimulator, load_cluster_nodes
from workload_generator import generate_synthetic_workload


def run_once(nodes, seed, node_order, run_id):
    pods = generate_synthetic_workload(seed=seed, num_pods=500)
    sim = SchedulerSimulator(nodes, policy="our_optimized",
                             record_decisions=True, node_order=node_order)
    res = sim.run(pods)
    return {
        "seed": seed,
        "run_id": run_id,
        "node_order": node_order,
        "decisions_hash": res["decisions_hash"],
        "fragmentation_rate": res["fragmentation_rate"],
        "active_nodes": res["active_nodes"],
        "n_decisions": len(sim.decisions),
        "placement_fingerprint": "|".join(f"{a}->{b}" for a, b, _ in sim.decisions[:20]),
    }, sim.decisions


def placement_distribution(decisions):
    from collections import Counter
    c = Counter(b for _, b, _ in decisions)
    return dict(c)


def main():
    nodes = load_cluster_nodes(NODE_CSV_GPU)
    rows = []
    dist_rows = []

    # Identical seed twice → bit-identical decisions
    for seed in [42, 7, 123]:
        r1, d1 = run_once(nodes, seed, "asc", 1)
        r2, d2 = run_once(nodes, seed, "asc", 2)
        identical = (d1 == d2) and (r1["decisions_hash"] == r2["decisions_hash"])
        rows.append({**r1, "pair_identical": identical, "compare_to_run": 2})
        rows.append({**r2, "pair_identical": identical, "compare_to_run": 1})
        print(f"seed={seed} asc identical={identical} hash={r1['decisions_hash']}")

    # Node-name ordering effect: asc vs desc sort of node list
    for seed in [42, 2024]:
        r_asc, d_asc = run_once(nodes, seed, "asc", 1)
        r_desc, d_desc = run_once(nodes, seed, "desc", 1)
        same = d_asc == d_desc
        rows.append({
            **r_asc,
            "pair_identical": same,
            "compare_to_run": "desc",
            "note": "asc_vs_desc_node_order",
        })
        rows.append({
            **r_desc,
            "pair_identical": same,
            "compare_to_run": "asc",
            "note": "asc_vs_desc_node_order",
        })
        dist_asc = placement_distribution(d_asc)
        dist_desc = placement_distribution(d_desc)
        # Jaccard over nodes used
        keys = set(dist_asc) | set(dist_desc)
        l1 = sum(abs(dist_asc.get(k, 0) - dist_desc.get(k, 0)) for k in keys)
        dist_rows.append({
            "seed": seed,
            "identical_placements": same,
            "l1_placement_diff": l1,
            "nodes_used_asc": len(dist_asc),
            "nodes_used_desc": len(dist_desc),
            "frag_asc": r_asc["fragmentation_rate"],
            "frag_desc": r_desc["fragmentation_rate"],
        })
        print(f"seed={seed} asc_vs_desc identical={same} L1={l1}")

    write_csv(RAW / "E9_determinism_raw.csv", rows)
    write_csv(PROCESSED / "E9_determinism.csv", dist_rows if dist_rows else rows)
    write_json(PROCESSED / "E9_determinism_detail.json", {
        "repeated_runs": [r for r in rows if r.get("compare_to_run") in (1, 2)],
        "ordering_effect": dist_rows,
        "note": "Tie-breaks use (score, node.sn) descending; identical seeds yield bit-identical decisions when node order is fixed.",
    })
    # Ensure processed CSV always has the determinism confirmation rows too
    confirm = []
    for seed in [42, 7, 123]:
        subset = [r for r in rows if r["seed"] == seed and r["node_order"] == "asc"]
        if len(subset) >= 2:
            confirm.append({
                "seed": seed,
                "run1_hash": subset[0]["decisions_hash"],
                "run2_hash": subset[1]["decisions_hash"],
                "bit_identical": subset[0]["pair_identical"],
                "ordering_l1_diff": next((d["l1_placement_diff"] for d in dist_rows if d["seed"] == seed), None),
            })
    # Merge confirm into processed for clarity
    write_csv(PROCESSED / "E9_determinism.csv", confirm + [
        {**d, "bit_identical": d["identical_placements"], "run1_hash": "", "run2_hash": "",
         "seed": d["seed"], "ordering_l1_diff": d["l1_placement_diff"]}
        for d in dist_rows
    ])
    print("E9 done.")


if __name__ == "__main__":
    main()
