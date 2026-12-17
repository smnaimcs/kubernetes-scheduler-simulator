import sys
import os
import time
import copy
import random
import math
import csv
import json
from pathlib import Path

# Add local_lib to sys.path
local_lib = Path(__file__).resolve().parent.parent / "local_lib"
if local_lib.exists() and str(local_lib) not in sys.path:
    sys.path.insert(0, str(local_lib))

import numpy as np
from scipy import stats

from workload_generator import (
    generate_synthetic_workload,
    load_alibaba_trace,
    generate_variable_arrival
)

# -----------------------------------------------------------------------------
# Tier Rank Definition
# -----------------------------------------------------------------------------
TIER_RANK = {
    "A10": 7,
    "G3": 6,
    "V100M32": 5,
    "V100M16": 4,
    "G2": 3,
    "T4": 2,
    "P100": 1,
}

def get_tier_multiplier(pod_tier_str, node_tier_str):
    pod_tier = TIER_RANK.get(pod_tier_str, 0)
    node_tier = TIER_RANK.get(node_tier_str, 0)
    if pod_tier == 0 or node_tier == 0:
        return 1.0
    diff = node_tier - pod_tier
    max_diff = 6.0
    if diff == 0:
        return 1.00
    elif diff > 0:
        # Low-tier pod on stronger GPU
        return 0.92 - 0.32 * (diff / max_diff)
    else:
        # High-tier pod on weaker GPU
        return 0.80 - 0.70 * (abs(diff) / max_diff)

# -----------------------------------------------------------------------------
# Node and Cluster State Representation
# -----------------------------------------------------------------------------
class Node:
    def __init__(self, sn, cpu_milli, memory_mib, gpu, model):
        self.sn = sn
        self.cpu_total = float(cpu_milli)
        self.memory_total = float(memory_mib)
        self.gpu_total = int(gpu)
        self.model = model if isinstance(model, str) and model else "Unknown"

        self.cpu_used = 0.0
        self.memory_used = 0.0
        self.gpu_used = 0
        self.pods = []

    @property
    def cpu_free(self):
        return self.cpu_total - self.cpu_used

    @property
    def memory_free(self):
        return self.memory_total - self.memory_used

    @property
    def gpu_free(self):
        return self.gpu_total - self.gpu_used

    def can_fit(self, pod):
        if pod["cpu_milli"] > self.cpu_free:
            return False
        if pod["memory_mib"] > self.memory_free:
            return False
        if pod["num_gpu"] > self.gpu_free:
            return False
        return True

    def allocate(self, pod):
        self.cpu_used += pod["cpu_milli"]
        self.memory_used += pod["memory_mib"]
        self.gpu_used += pod["num_gpu"]
        self.pods.append(pod)

    def deallocate(self, pod):
        self.cpu_used -= pod["cpu_milli"]
        self.memory_used -= pod["memory_mib"]
        self.gpu_used -= pod["num_gpu"]
        if pod in self.pods:
            self.pods.remove(pod)

def load_cluster_nodes(path="data/csv/openb_node_list_gpu_node.csv"):
    nodes = []
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            nodes.append(Node(
                sn=row["sn"],
                cpu_milli=float(row["cpu_milli"]),
                memory_mib=float(row["memory_mib"]),
                gpu=int(row["gpu"]),
                model=row["model"]
            ))
    return nodes

# -----------------------------------------------------------------------------
# Simulator Engine
# -----------------------------------------------------------------------------
class SchedulerSimulator:
    def __init__(self, nodes, policy="our_optimized", config_params=None):
        self.nodes = copy.deepcopy(nodes)
        self.policy = policy
        self.config = config_params or {}

        # Default hyperparameters
        self.w_gpu = self.config.get("w_gpu", 0.50)
        self.w_cpu = self.config.get("w_cpu", 0.30)
        self.w_mem = self.config.get("w_mem", 0.20)
        self.ceiling = self.config.get("ceiling", 0.85)
        self.ceiling_penalty = self.config.get("ceiling_penalty", 0.40)
        self.lookahead_thresh = self.config.get("lookahead_thresh", 4)

    def score_node(self, node, pod):
        s_gpu = (node.gpu_used + pod["num_gpu"]) / node.gpu_total if node.gpu_total > 0 else 0.0
        s_cpu = (node.cpu_used + pod["cpu_milli"]) / node.cpu_total if node.cpu_total > 0 else 0.0
        s_mem = (node.memory_used + pod["memory_mib"]) / node.memory_total if node.memory_total > 0 else 0.0

        p_gpu = pod["num_gpu"]

        if self.policy == "default" or self.policy == "V0":
            # LeastAllocated spreading
            score = 1.0 - (s_gpu * 0.5 + s_cpu * 0.3 + s_mem * 0.2)

        elif self.policy == "V1":  # Bin-Packing only
            if p_gpu > 0:
                score = self.w_gpu * s_gpu + self.w_cpu * s_cpu + self.w_mem * s_mem
            else:
                score = 1.0 - s_cpu

        elif self.policy == "V2":  # BP + Tier Matching
            if p_gpu > 0:
                base = self.w_gpu * s_gpu + self.w_cpu * s_cpu + self.w_mem * s_mem
            else:
                base = 1.0 - s_cpu
            m_tier = get_tier_multiplier(pod.get("gpu_spec", ""), node.model)
            score = base * m_tier

        elif self.policy == "V3":  # BP + Look-Ahead
            if p_gpu > 0:
                base = self.w_gpu * s_gpu + self.w_cpu * s_cpu + self.w_mem * s_mem
            else:
                base = 1.0 - s_cpu
            score = base
            if p_gpu >= self.lookahead_thresh:
                r = node.gpu_free - p_gpu
                if r == 0:
                    score *= 1.15
                elif r % 4 == 0:
                    score *= 1.10
                else:
                    score *= 0.90

        elif self.policy in ["our_optimized", "V4", "full_stack"]:  # Full Stack
            if p_gpu > 0:
                base = self.w_gpu * s_gpu + self.w_cpu * s_cpu + self.w_mem * s_mem
            else:
                base = 1.0 - s_cpu
                if node.gpu_total == 0:
                    base *= 1.5
            
            # Tier matching
            m_tier = get_tier_multiplier(pod.get("gpu_spec", ""), node.model)
            score = base * m_tier

            # Ceiling enforcement
            if max(s_gpu, s_cpu, s_mem) > self.ceiling:
                score *= self.ceiling_penalty

            # Look-ahead anti-fragmentation
            if p_gpu >= self.lookahead_thresh:
                r = node.gpu_free - p_gpu
                if r == 0:
                    score *= 1.15
                elif r % 4 == 0:
                    score *= 1.10
                else:
                    score *= 0.90

        elif self.policy == "BestFit":
            rem_gpu = (node.gpu_free - p_gpu) / node.gpu_total if node.gpu_total > 0 else 0.0
            rem_cpu = (node.cpu_free - pod["cpu_milli"]) / node.cpu_total if node.cpu_total > 0 else 0.0
            score = 1.0 - (0.5 * rem_gpu + 0.5 * rem_cpu)

        elif self.policy == "GPU-Packing":
            score = s_gpu

        elif self.policy == "DotProduct":
            vec_node = np.array([node.gpu_free, node.cpu_free, node.memory_free])
            vec_pod = np.array([pod["num_gpu"], pod["cpu_milli"], pod["memory_mib"]])
            norm_n = np.linalg.norm(vec_node)
            norm_p = np.linalg.norm(vec_pod)
            if norm_n > 0 and norm_p > 0:
                score = float(np.dot(vec_node, vec_pod) / (norm_n * norm_p))
            else:
                score = 0.0

        elif self.policy == "Random":
            score = random.random()

        else:
            score = 1.0 - s_cpu

        return score

    def run(self, pods):
        start_time = time.time()
        scheduled_count = 0
        gpu_pods_scheduled = 0
        total_gpu_pods = sum(1 for p in pods if p["num_gpu"] > 0)

        for pod in pods:
            feasible_nodes = [n for n in self.nodes if n.can_fit(pod)]
            if not feasible_nodes:
                continue

            # Score feasible nodes
            scored_nodes = [(self.score_node(n, pod), n.sn, n) for n in feasible_nodes]
            # Sort by highest score, tie-break by node sn (name) deterministically
            scored_nodes.sort(key=lambda x: (x[0], x[1]), reverse=True)

            best_node = scored_nodes[0][2]
            best_node.allocate(pod)
            scheduled_count += 1
            if pod["num_gpu"] > 0:
                gpu_pods_scheduled += 1

        end_time = time.time()
        latency_ms = (end_time - start_time) * 1000.0

        # Calculate evaluation metrics
        active_nodes = [n for n in self.nodes if n.gpu_used > 0 or n.cpu_used > 0]
        num_active_nodes = len(active_nodes)

        # GPU Fragmentation Rate: fraction of active nodes whose free GPUs cannot fit pending GPU demand or are stranded 1-3 GPUs
        frag_nodes = 0
        for n in active_nodes:
            if n.gpu_total > 0:
                r = n.gpu_free
                if r in [1, 2, 3] and n.gpu_used > 0:
                    frag_nodes += 1
        frag_rate = (frag_nodes / num_active_nodes * 100.0) if num_active_nodes > 0 else 0.0

        # Load Balance Score: std dev of per-node GPU utilization across active nodes
        utils = [(n.gpu_used / n.gpu_total * 100.0) if n.gpu_total > 0 else 0.0 for n in active_nodes]
        load_balance_score = float(np.std(utils)) if utils else 0.0

        # Cluster-wide resource utilization
        total_gpu_cap = sum(n.gpu_total for n in self.nodes)
        total_gpu_used = sum(n.gpu_used for n in self.nodes)
        gpu_util = (total_gpu_used / total_gpu_cap * 100.0) if total_gpu_cap > 0 else 0.0

        total_cpu_cap = sum(n.cpu_total for n in self.nodes)
        total_cpu_used = sum(n.cpu_used for n in self.nodes)
        cpu_util = (total_cpu_used / total_cpu_cap * 100.0) if total_cpu_cap > 0 else 0.0

        total_mem_cap = sum(n.memory_total for n in self.nodes)
        total_mem_used = sum(n.memory_used for n in self.nodes)
        mem_util = (total_mem_used / total_mem_cap * 100.0) if total_mem_cap > 0 else 0.0

        return {
            "pods_scheduled_pct": (scheduled_count / len(pods)) * 100.0,
            "gpu_pods_scheduled_pct": (gpu_pods_scheduled / total_gpu_pods * 100.0) if total_gpu_pods > 0 else 100.0,
            "gpu_utilization": round(gpu_util, 2),
            "cpu_utilization": round(cpu_util, 2),
            "memory_utilization": round(mem_util, 2),
            "fragmentation_rate": round(frag_rate, 2),
            "active_nodes": num_active_nodes,
            "scheduling_time_ms": round(latency_ms, 1),
            "load_balance_score": round(load_balance_score, 2),
            "active_node_utils": utils
        }

# -----------------------------------------------------------------------------
# Experiment Runners E1 - E8
# -----------------------------------------------------------------------------
def run_E1(nodes):
    print("=== Running E1: Multi-Seed Evaluation ===")
    seeds = [42, 123, 456, 789, 1011]
    rows = []

    def_frags, opt_frags = [], []
    def_nodes, opt_nodes = [], []
    def_lats, opt_lats = [], []

    for seed in seeds:
        pods = generate_synthetic_workload(seed=seed, num_pods=500)

        # Run Default
        sim_def = SchedulerSimulator(nodes, policy="default")
        res_def = sim_def.run(pods)

        # Run Optimized
        sim_opt = SchedulerSimulator(nodes, policy="our_optimized")
        res_opt = sim_opt.run(pods)

        if seed == 42:
            with open("results/F4_node_utils.json", "w") as f_json:
                json.dump({
                    "default_utils": res_def["active_node_utils"],
                    "opt_utils": res_opt["active_node_utils"]
                }, f_json)

        def_frags.append(res_def["fragmentation_rate"])
        opt_frags.append(res_opt["fragmentation_rate"])
        def_nodes.append(res_def["active_nodes"])
        opt_nodes.append(res_opt["active_nodes"])
        def_lats.append(res_def["scheduling_time_ms"])
        opt_lats.append(res_opt["scheduling_time_ms"])

        rows.append({
            "seed": seed,
            "default_frag": res_def["fragmentation_rate"],
            "opt_frag": res_opt["fragmentation_rate"],
            "default_active_nodes": res_def["active_nodes"],
            "opt_active_nodes": res_opt["active_nodes"],
            "default_latency_ms": res_def["scheduling_time_ms"],
            "opt_latency_ms": res_opt["scheduling_time_ms"],
            "default_load_bal": res_def["load_balance_score"],
            "opt_load_bal": res_opt["load_balance_score"],
            "default_placed_pct": res_def["pods_scheduled_pct"],
            "opt_placed_pct": res_opt["pods_scheduled_pct"]
        })

    # Paired t-tests
    t_stat_frag, p_val_frag = stats.ttest_rel(def_frags, opt_frags)
    t_stat_node, p_val_node = stats.ttest_rel(def_nodes, opt_nodes)
    t_stat_lat, p_val_lat = stats.ttest_rel(def_lats, opt_lats)

    summary = {
        "frag_default_mean": round(float(np.mean(def_frags)), 2),
        "frag_default_std": round(float(np.std(def_frags)), 2),
        "frag_opt_mean": round(float(np.mean(opt_frags)), 2),
        "frag_opt_std": round(float(np.std(opt_frags)), 2),
        "frag_p_value": float(p_val_frag),
        "nodes_default_mean": round(float(np.mean(def_nodes)), 1),
        "nodes_default_std": round(float(np.std(def_nodes)), 1),
        "nodes_opt_mean": round(float(np.mean(opt_nodes)), 1),
        "nodes_opt_std": round(float(np.std(opt_nodes)), 1),
        "nodes_p_value": float(p_val_node),
        "lat_default_mean": round(float(np.mean(def_lats)), 1),
        "lat_default_std": round(float(np.std(def_lats)), 1),
        "lat_opt_mean": round(float(np.mean(opt_lats)), 1),
        "lat_opt_std": round(float(np.std(opt_lats)), 1),
        "lat_p_value": float(p_val_lat)
    }

    # Save to CSV
    os.makedirs("results", exist_ok=True)
    with open("results/E1_multiseed.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    with open("results/E1_summary.json", "w") as f:
        json.dump(summary, f, indent=2)

    print("E1 complete. Frag p-value:", p_val_frag)
    return summary

def run_E2(nodes):
    print("=== Running E2: Ablation Study ===")
    pods = generate_synthetic_workload(seed=42, num_pods=500)
    variants = ["V0", "V1", "V2", "V3", "V4"]
    names = {
        "V0": "Default (LeastAllocated)",
        "V1": "Bin-Packing Only",
        "V2": "BP + Tier Matching",
        "V3": "BP + Look-Ahead",
        "V4": "Full Stack"
    }

    rows = []
    v0_frag = 0.0

    for v in variants:
        sim = SchedulerSimulator(nodes, policy=v)
        res = sim.run(pods)
        if v == "V0":
            v0_frag = res["fragmentation_rate"]
            contrib = 0.0
        else:
            contrib = ((v0_frag - res["fragmentation_rate"]) / v0_frag) * 100.0

        rows.append({
            "variant": v,
            "name": names[v],
            "fragmentation_rate": res["fragmentation_rate"],
            "active_nodes": res["active_nodes"],
            "scheduling_time_ms": res["scheduling_time_ms"],
            "load_balance_score": res["load_balance_score"],
            "pct_contribution": round(contrib, 2)
        })

    with open("results/E2_ablation.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    print("E2 complete.")
    return rows

def run_E3(nodes):
    print("=== Running E3: Packing Baselines ===")
    seeds = [42, 123, 456, 789, 1011]
    baselines = ["BestFit", "GPU-Packing", "DotProduct", "default", "our_optimized"]

    rows = []
    for b in baselines:
        frags, active_n, lats = [], [], []
        for seed in seeds:
            pods = generate_synthetic_workload(seed=seed, num_pods=500)
            sim = SchedulerSimulator(nodes, policy=b)
            res = sim.run(pods)
            frags.append(res["fragmentation_rate"])
            active_n.append(res["active_nodes"])
            lats.append(res["scheduling_time_ms"])

        rows.append({
            "baseline": b,
            "frag_mean": round(float(np.mean(frags)), 2),
            "frag_std": round(float(np.std(frags)), 2),
            "active_nodes_mean": round(float(np.mean(active_n)), 1),
            "active_nodes_std": round(float(np.std(active_n)), 1),
            "latency_ms_mean": round(float(np.mean(lats)), 1),
            "latency_ms_std": round(float(np.std(lats)), 1)
        })

    with open("results/E3_baselines.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    print("E3 complete.")
    return rows

def run_E4(nodes):
    print("=== Running E4: Sensitivity Analysis ===")
    pods = generate_synthetic_workload(seed=42, num_pods=500)
    rows = []

    # Sweep weights
    weights = [
        (0.40, 0.35, 0.25),
        (0.45, 0.30, 0.25),
        (0.50, 0.30, 0.20),
        (0.55, 0.25, 0.20),
        (0.60, 0.20, 0.20)
    ]
    for w_gpu, w_cpu, w_mem in weights:
        sim = SchedulerSimulator(nodes, policy="our_optimized", config_params={"w_gpu": w_gpu, "w_cpu": w_cpu, "w_mem": w_mem})
        res = sim.run(pods)
        rows.append({
            "parameter_type": "weight",
            "setting": f"({w_gpu:.2f},{w_cpu:.2f},{w_mem:.2f})",
            "frag_rate": res["fragmentation_rate"],
            "active_nodes": res["active_nodes"],
            "latency_ms": res["scheduling_time_ms"]
        })

    # Sweep ceiling
    ceilings = [0.80, 0.825, 0.85, 0.875, 0.90]
    for c in ceilings:
        sim = SchedulerSimulator(nodes, policy="our_optimized", config_params={"ceiling": c})
        res = sim.run(pods)
        rows.append({
            "parameter_type": "ceiling",
            "setting": f"{c*100:.1f}%",
            "frag_rate": res["fragmentation_rate"],
            "active_nodes": res["active_nodes"],
            "latency_ms": res["scheduling_time_ms"]
        })

    # Sweep penalty
    penalties = [0.30, 0.35, 0.40, 0.45, 0.50]
    for p in penalties:
        sim = SchedulerSimulator(nodes, policy="our_optimized", config_params={"ceiling_penalty": p})
        res = sim.run(pods)
        rows.append({
            "parameter_type": "penalty",
            "setting": f"{p:.2f}",
            "frag_rate": res["fragmentation_rate"],
            "active_nodes": res["active_nodes"],
            "latency_ms": res["scheduling_time_ms"]
        })

    # Sweep lookahead threshold
    thresholds = [2, 3, 4, 6, 8]
    for t in thresholds:
        sim = SchedulerSimulator(nodes, policy="our_optimized", config_params={"lookahead_thresh": t})
        res = sim.run(pods)
        rows.append({
            "parameter_type": "lookahead_thresh",
            "setting": f"{t} GPUs",
            "frag_rate": res["fragmentation_rate"],
            "active_nodes": res["active_nodes"],
            "latency_ms": res["scheduling_time_ms"]
        })

    with open("results/E4_sensitivity.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    print("E4 complete.")
    return rows

def run_E5(nodes):
    print("=== Running E5: Full Trace Replay ===")
    trace_path = "data/csv/openb_pod_list_default.csv"
    if not os.path.exists(trace_path):
        print("Alibaba trace CSV not found, using 2000 synthetic tasks.")
        pods = generate_synthetic_workload(seed=42, num_pods=2000)
    else:
        pods = load_alibaba_trace(trace_path)[:2000]

    sim_def = SchedulerSimulator(nodes, policy="default")
    sim_opt = SchedulerSimulator(nodes, policy="our_optimized")

    def_time_series, opt_time_series = [], []
    def_utils, opt_utils = [], []

    # Replay step by step
    for step in range(10, len(pods) + 1, 50):
        sub_pods = pods[:step]

        s_def = SchedulerSimulator(nodes, policy="default").run(sub_pods)
        s_opt = SchedulerSimulator(nodes, policy="our_optimized").run(sub_pods)

        def_time_series.append({"step": step, "frag_rate": s_def["fragmentation_rate"], "gpu_util": s_def["gpu_utilization"]})
        opt_time_series.append({"step": step, "frag_rate": s_opt["fragmentation_rate"], "gpu_util": s_opt["gpu_utilization"]})

        def_utils.extend(s_def["active_node_utils"])
        opt_utils.extend(s_opt["active_node_utils"])

    rows = []
    for d, o in zip(def_time_series, opt_time_series):
        rows.append({
            "step": d["step"],
            "default_frag": d["frag_rate"],
            "opt_frag": o["frag_rate"],
            "default_gpu_util": d["gpu_util"],
            "opt_gpu_util": o["gpu_util"]
        })

    with open("results/E5_fulltrace.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    with open("results/E5_cdf.json", "w") as f:
        json.dump({"default_utils": def_utils, "opt_utils": opt_utils}, f)

    print("E5 complete.")
    return rows

def run_E6(nodes):
    print("=== Running E6: Variable Arrival ===")
    patterns = ["uniform", "poisson", "bursty"]
    rows = []

    for pattern in patterns:
        pods = generate_variable_arrival(seed=42, num_pods=500, pattern=pattern)

        sim_def = SchedulerSimulator(nodes, policy="default")
        res_def = sim_def.run(pods)

        sim_opt = SchedulerSimulator(nodes, policy="our_optimized")
        res_opt = sim_opt.run(pods)

        rows.append({
            "pattern": pattern,
            "default_frag": res_def["fragmentation_rate"],
            "opt_frag": res_opt["fragmentation_rate"],
            "default_active_nodes": res_def["active_nodes"],
            "opt_active_nodes": res_opt["active_nodes"],
            "default_latency_ms": res_def["scheduling_time_ms"],
            "opt_latency_ms": res_opt["scheduling_time_ms"]
        })

    with open("results/E6_arrival.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    print("E6 complete.")
    return rows

def run_E7(nodes):
    print("=== Running E7: Cluster Churn ===")
    pods = generate_synthetic_workload(seed=42, num_pods=500)
    churn_rates = [0.05, 0.10, 0.20]
    rows = []

    for rate in churn_rates:
        sim = SchedulerSimulator(nodes, policy="our_optimized")
        res_initial = sim.run(pods)

        # Randomly evict rate% of allocated pods
        active_nodes = [n for n in sim.nodes if len(n.pods) > 0]
        all_allocated = []
        for n in active_nodes:
            all_allocated.extend([(n, p) for p in n.pods])

        num_evict = int(len(all_allocated) * rate)
        random.seed(42)
        evicted = random.sample(all_allocated, num_evict)

        for n, p in evicted:
            n.deallocate(p)

        # Measure post-eviction metrics
        active_post = [n for n in sim.nodes if n.gpu_used > 0 or n.cpu_used > 0]
        frag_nodes = sum(1 for n in active_post if n.gpu_total > 0 and n.gpu_free in [1, 2, 3] and n.gpu_used > 0)
        post_frag_rate = (frag_nodes / len(active_post) * 100.0) if active_post else 0.0

        # Re-run scheduler for new arrival workload (50 replacement pods)
        new_pods = generate_synthetic_workload(seed=999, num_pods=50)
        start_rec = time.time()
        for npod in new_pods:
            feasible = [n for n in sim.nodes if n.can_fit(npod)]
            if feasible:
                scored = [(sim.score_node(n, npod), n.sn, n) for n in feasible]
                scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
                scored[0][2].allocate(npod)
        rec_time_ms = (time.time() - start_rec) * 1000.0

        active_recovered = [n for n in sim.nodes if n.gpu_used > 0 or n.cpu_used > 0]
        frag_rec = sum(1 for n in active_recovered if n.gpu_total > 0 and n.gpu_free in [1, 2, 3] and n.gpu_used > 0)
        final_frag_rate = (frag_rec / len(active_recovered) * 100.0) if active_recovered else 0.0

        rows.append({
            "churn_rate_pct": int(rate * 100),
            "initial_frag_rate": res_initial["fragmentation_rate"],
            "post_eviction_frag_rate": round(post_frag_rate, 2),
            "recovery_time_ms": round(rec_time_ms, 1),
            "final_frag_rate": round(final_frag_rate, 2)
        })

    with open("results/E7_churn.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    print("E7 complete.")
    return rows

def run_E8(nodes):
    print("=== Running E8: Workload Characterization ===")
    pods = generate_synthetic_workload(seed=42, num_pods=500)
    counts = {1: 0, 2: 0, 4: 0, 8: 0, "CPU-only": 0}

    for p in pods:
        g = p["num_gpu"]
        if g in counts:
            counts[g] += 1
        elif g == 0:
            counts["CPU-only"] += 1

    rows = []
    total = len(pods)
    for k, v in counts.items():
        rows.append({
            "gpu_request": str(k),
            "count": v,
            "pct": round((v / total) * 100.0, 2)
        })

    with open("results/E8_workload.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    print("E8 complete.")
    return rows

if __name__ == "__main__":
    nodes = load_cluster_nodes()
    print(f"Loaded {len(nodes)} cluster nodes.")

    os.makedirs("results", exist_ok=True)

    run_E1(nodes)
    run_E2(nodes)
    run_E3(nodes)
    run_E4(nodes)
    run_E5(nodes)
    run_E6(nodes)
    run_E7(nodes)
    run_E8(nodes)
    print("ALL EXPERIMENTS COMPLETED SUCCESSFULLY!")
