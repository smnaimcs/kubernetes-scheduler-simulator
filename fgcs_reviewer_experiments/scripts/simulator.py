#!/usr/bin/env python3
"""
Pure-Python scheduler simulator for FGCS reviewer experiments.

Models the TierBinPackingScorePlugin scoring logic plus packing baselines
(FGD approximation, BFE, Best-Fit, GPU-Packing, Dot-Product, NaiveBP, default).
"""
from __future__ import annotations

import copy
import csv
import hashlib
import random
import time
from typing import Any

import numpy as np

TIER_RANK = {
    "A10": 7,
    "G3": 6,
    "V100M32": 5,
    "V100M16": 4,
    "G2": 3,
    "T4": 2,
    "P100": 1,
}


def get_tier_multiplier(pod_tier_str: str, node_tier_str: str) -> float:
    # gpu_spec may be pipe-separated (V100M16|V100M32); take first known.
    candidates = [t for t in str(pod_tier_str or "").split("|") if t]
    pod_tier = 0
    for c in candidates:
        if c in TIER_RANK:
            pod_tier = TIER_RANK[c]
            break
    node_tier = TIER_RANK.get(node_tier_str, 0)
    if pod_tier == 0 or node_tier == 0:
        return 1.0
    diff = node_tier - pod_tier
    max_diff = 6.0
    if diff == 0:
        return 1.00
    if diff > 0:
        return 0.92 - 0.32 * (diff / max_diff)
    return 0.80 - 0.70 * (abs(diff) / max_diff)


class Node:
    def __init__(self, sn, cpu_milli, memory_mib, gpu, model):
        self.sn = sn
        self.cpu_total = float(cpu_milli)
        self.memory_total = float(memory_mib)
        self.gpu_total = int(gpu)
        model_s = model if isinstance(model, str) else ""
        if model_s.lower() in ("nan", "none", ""):
            model_s = "Unknown"
        self.model = model_s
        self.cpu_used = 0.0
        self.memory_used = 0.0
        self.gpu_used = 0
        self.pods = []
        self.failed = False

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
        if self.failed:
            return False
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


def load_cluster_nodes(path, include_cpu_only: bool = False):
    nodes = []
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            gpu = int(float(row["gpu"]))
            if not include_cpu_only and gpu <= 0:
                continue
            nodes.append(Node(
                sn=row["sn"],
                cpu_milli=float(row["cpu_milli"]),
                memory_mib=float(row["memory_mib"]),
                gpu=gpu,
                model=row.get("model", ""),
            ))
    # Stable order for determinism experiments
    nodes.sort(key=lambda n: n.sn)
    return nodes


def frag_metrics(nodes) -> dict:
    """
    Fragmentation diagnostics.

    Primary ratio (unchanged meaning used by E1–E6):
      frag_partial_over_free = 100 * (free GPUs on partial nodes) / (all free GPUs)

    At near-saturation packing policies drive empty-node free → 0, so the ratio
    hits 100% even when absolute stranded capacity is tiny. Additive fields below
    make that regime interpretable without changing the primary ratio.
    """
    alive = [n for n in nodes if not n.failed]
    total_free = sum(n.gpu_free for n in alive)
    partial_free = sum(
        n.gpu_free for n in alive if 0 < n.gpu_used < n.gpu_total
    )
    empty_free = sum(
        n.gpu_free for n in alive if n.gpu_used == 0 and n.gpu_total > 0
    )
    total_cap = sum(n.gpu_total for n in alive)
    ratio = (partial_free / total_free * 100.0) if total_free > 0 else 0.0
    stranded_over_cap = (partial_free / total_cap * 100.0) if total_cap > 0 else 0.0
    return {
        "frag_partial_over_free": round(ratio, 2),
        "stranded_free_gpus": int(partial_free),
        "empty_node_free_gpus": int(empty_free),
        "total_free_gpus": int(total_free),
        "total_gpu_capacity": int(total_cap),
        "frag_stranded_over_capacity": round(stranded_over_cap, 2),
        "saturation_degenerate": bool(total_free > 0 and empty_free == 0),
    }


def frag_rate(nodes) -> float:
    """Backward-compatible primary fragmentation ratio (partial_free / total_free)."""
    return frag_metrics(nodes)["frag_partial_over_free"]


class SchedulerSimulator:
    """Score-based scheduler with multiple policies."""

    def __init__(self, nodes, policy: str = "our_optimized", config_params=None,
                 record_decisions: bool = False, node_order: str = "asc"):
        self.nodes = copy.deepcopy(nodes)
        if node_order == "desc":
            self.nodes.sort(key=lambda n: n.sn, reverse=True)
        elif node_order == "asc":
            self.nodes.sort(key=lambda n: n.sn)
        # else keep given order
        self.policy = policy
        self.config = config_params or {}
        self.w_gpu = self.config.get("w_gpu", 0.50)
        self.w_cpu = self.config.get("w_cpu", 0.30)
        self.w_mem = self.config.get("w_mem", 0.20)
        self.ceiling = self.config.get("ceiling", 0.85)
        self.ceiling_penalty = self.config.get("ceiling_penalty", 0.40)
        self.lookahead_thresh = self.config.get("lookahead_thresh", 4)
        # Diagnostic knobs (E2 D1/D2): default preserves full-stack behaviour.
        self.disable_tier = bool(self.config.get("disable_tier", False))
        self.record_decisions = record_decisions
        self.decisions = []  # (pod_name, node_sn, score)
        self.per_pod_latency_ms = []
        self.cpu_on_gpu_events = []  # for E8

    def _base_pack(self, node, pod) -> float:
        s_gpu = (node.gpu_used + pod["num_gpu"]) / node.gpu_total if node.gpu_total > 0 else 0.0
        s_cpu = (node.cpu_used + pod["cpu_milli"]) / node.cpu_total if node.cpu_total > 0 else 0.0
        s_mem = (node.memory_used + pod["memory_mib"]) / node.memory_total if node.memory_total > 0 else 0.0
        p_gpu = pod["num_gpu"]
        if p_gpu > 0:
            base = self.w_gpu * s_gpu + self.w_cpu * s_cpu + self.w_mem * s_mem
        else:
            base = s_cpu
            if node.gpu_total == 0:
                base *= 1.5
        return base, s_gpu, s_cpu, s_mem

    def _apply_lookahead(self, base: float, node, p_gpu: int) -> float:
        if p_gpu >= self.lookahead_thresh:
            r = node.gpu_free - p_gpu
            if r == 0:
                base *= 1.15
            elif r % 4 == 0:
                base *= 1.10
            else:
                base *= 0.90
        return base

    def score_node(self, node, pod) -> float:
        policy = self.policy
        p_gpu = pod["num_gpu"]
        s_gpu = (node.gpu_used + p_gpu) / node.gpu_total if node.gpu_total > 0 else 0.0
        s_cpu = (node.cpu_used + pod["cpu_milli"]) / node.cpu_total if node.cpu_total > 0 else 0.0
        s_mem = (node.memory_used + pod["memory_mib"]) / node.memory_total if node.memory_total > 0 else 0.0

        # Default kube-scheduler LeastAllocated spreading
        if policy in ("default", "V0", "LeastAllocated"):
            return 1.0 - (s_gpu * 0.50 + s_cpu * 0.30 + s_mem * 0.20)

        # Naive bin-packing: maximize GPU util only (no tier / lookahead / ceiling)
        if policy in ("NaiveBP", "naive_binpacking", "e"):
            return s_gpu if p_gpu > 0 else s_cpu

        # Ablation (a): bin-packing alone
        if policy in ("V1", "BP", "binpacking", "a"):
            base, _, _, _ = self._base_pack(node, pod)
            return base

        # Ablation (b): BP + look-ahead (no tier)
        if policy in ("BP_LA", "b"):
            base, _, _, _ = self._base_pack(node, pod)
            return self._apply_lookahead(base, node, p_gpu)

        # Ablation (c): BP + tier-matching (no look-ahead / ceiling)
        if policy in ("V2", "BP_Tier", "c"):
            base, _, _, _ = self._base_pack(node, pod)
            return base * get_tier_multiplier(pod.get("gpu_spec", ""), node.model)

        # Full stack / proposed
        if policy in ("V4", "our_optimized", "full_stack", "TierBinPacking", "d", "proposed"):
            base, sg, sc, sm = self._base_pack(node, pod)
            if not self.disable_tier:
                base *= get_tier_multiplier(pod.get("gpu_spec", ""), node.model)
            base = self._apply_lookahead(base, node, p_gpu)
            if max(sg, sc, sm) > self.ceiling:
                base *= self.ceiling_penalty
            return base

        # V3 legacy: BP + tier + look-ahead (no ceiling) — useful intermediate
        if policy == "V3":
            base, _, _, _ = self._base_pack(node, pod)
            base *= get_tier_multiplier(pod.get("gpu_spec", ""), node.model)
            return self._apply_lookahead(base, node, p_gpu)

        # Best-Fit: minimize remaining capacity
        if policy in ("BestFit", "Best-Fit"):
            rem_gpu = (node.gpu_free - p_gpu) / node.gpu_total if node.gpu_total > 0 else 0.0
            rem_cpu = (node.cpu_free - pod["cpu_milli"]) / node.cpu_total if node.cpu_total > 0 else 0.0
            return 1.0 - (0.5 * rem_gpu + 0.5 * rem_cpu)

        # BFE (Best-Fit Exclusive): minimize leftover exclusive GPUs after placement
        if policy in ("BFE", "BestFitExclusive"):
            if node.gpu_total <= 0:
                return s_cpu
            leftover = node.gpu_free - p_gpu
            # Higher score for smaller non-negative leftover; tiny CPU tie-break
            return 1000.0 - leftover * 10.0 - (1.0 - s_cpu)

        # GPU-Packing
        if policy in ("GPU-Packing", "GPUPacking"):
            return s_gpu

        # Dot-product similarity
        if policy in ("DotProduct", "Dot-product"):
            vec_node = np.array([node.gpu_free, node.cpu_free, node.memory_free], dtype=float)
            vec_pod = np.array([p_gpu, pod["cpu_milli"], pod["memory_mib"]], dtype=float)
            norm_n = np.linalg.norm(vec_node)
            norm_p = np.linalg.norm(vec_pod)
            if norm_n > 0 and norm_p > 0:
                return float(np.dot(vec_node, vec_pod) / (norm_n * norm_p))
            return 0.0

        # FGD approximation: score by reduction in stranded (partial) free GPUs
        if policy in ("FGD", "fgd"):
            before = 1.0 if (0 < node.gpu_used < node.gpu_total and node.gpu_free > 0) else 0.0
            after_used = node.gpu_used + p_gpu
            after_free = node.gpu_total - after_used
            after = 1.0 if (0 < after_used < node.gpu_total and after_free > 0) else 0.0
            # Prefer placements that clear partial nodes / pack tightly
            reduction = before - after
            pack = s_gpu if node.gpu_total > 0 else s_cpu
            return 10.0 * reduction + pack

        if policy == "Random":
            return random.random()

        # Fallback
        base, _, _, _ = self._base_pack(node, pod)
        return base

    def place_one(self, pod) -> Any:
        t0 = time.perf_counter()
        feasible = [n for n in self.nodes if n.can_fit(pod)]
        if not feasible:
            self.per_pod_latency_ms.append((time.perf_counter() - t0) * 1000.0)
            return None
        scored = [(self.score_node(n, pod), n.sn, n) for n in feasible]
        scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
        best_score, best_sn, best_node = scored[0]
        best_node.allocate(pod)
        if self.record_decisions:
            self.decisions.append((pod["name"], best_sn, float(best_score)))
        if pod["num_gpu"] == 0 and best_node.gpu_total > 0:
            # CPU pod on GPU node: record soft penalty relative to CPU-only bonus path
            penalty = 1.0 / 1.5  # inverse of CPU-only-node bonus
            self.cpu_on_gpu_events.append({
                "pod": pod["name"],
                "node": best_sn,
                "node_gpu_total": best_node.gpu_total,
                "score": float(best_score),
                "implied_penalty_vs_cpu_node_bonus": round(penalty, 4),
            })
        self.per_pod_latency_ms.append((time.perf_counter() - t0) * 1000.0)
        return best_node

    def run(self, pods):
        start = time.time()
        scheduled = 0
        gpu_scheduled = 0
        total_gpu_pods = sum(1 for p in pods if p["num_gpu"] > 0)

        for pod in pods:
            node = self.place_one(pod)
            if node is not None:
                scheduled += 1
                if pod["num_gpu"] > 0:
                    gpu_scheduled += 1

        wall_ms = (time.time() - start) * 1000.0
        return self._metrics(pods, scheduled, gpu_scheduled, total_gpu_pods, wall_ms)

    def _metrics(self, pods, scheduled, gpu_scheduled, total_gpu_pods, wall_ms):
        active = [n for n in self.nodes if (not n.failed) and (n.gpu_used > 0 or n.cpu_used > 0)]
        utils = [
            (n.gpu_used / n.gpu_total * 100.0) if n.gpu_total > 0 else 0.0
            for n in active
        ]
        total_gpu_cap = sum(n.gpu_total for n in self.nodes if not n.failed)
        total_gpu_used = sum(n.gpu_used for n in self.nodes if not n.failed)
        gpu_util = (total_gpu_used / total_gpu_cap * 100.0) if total_gpu_cap > 0 else 0.0

        lats = self.per_pod_latency_ms
        def pct(arr, p):
            if not arr:
                return 0.0
            return float(np.percentile(arr, p))

        fm = frag_metrics(self.nodes)
        return {
            "pods_scheduled_pct": (scheduled / len(pods)) * 100.0 if pods else 0.0,
            "gpu_pods_scheduled_pct": (gpu_scheduled / total_gpu_pods * 100.0) if total_gpu_pods else 100.0,
            "gpu_utilization": round(gpu_util, 2),
            # Primary ratio — identical definition to pre-fix E1–E6.
            "fragmentation_rate": fm["frag_partial_over_free"],
            "active_nodes": len(active),
            "scheduling_time_ms": round(wall_ms, 3),
            "load_balance_score": round(float(np.std(utils)) if utils else 0.0, 2),
            "active_node_utils": utils,
            "latency_p50_ms": round(pct(lats, 50), 4),
            "latency_p95_ms": round(pct(lats, 95), 4),
            "latency_p99_ms": round(pct(lats, 99), 4),
            "cpu_on_gpu_count": len(self.cpu_on_gpu_events),
            "decisions_hash": self.decisions_hash(),
            # Fix A additive saturation diagnostics (E2 / saturated runs).
            "frag_partial_over_free": fm["frag_partial_over_free"],
            "stranded_free_gpus": fm["stranded_free_gpus"],
            "empty_node_free_gpus": fm["empty_node_free_gpus"],
            "total_free_gpus": fm["total_free_gpus"],
            "total_gpu_capacity": fm["total_gpu_capacity"],
            "frag_stranded_over_capacity": fm["frag_stranded_over_capacity"],
            "saturation_degenerate": fm["saturation_degenerate"],
        }

    def decisions_hash(self) -> str:
        if not self.decisions:
            return ""
        blob = "|".join(f"{a}:{b}:{c:.6f}" for a, b, c in self.decisions)
        return hashlib.sha256(blob.encode()).hexdigest()[:16]


def mean_std(vals):
    arr = np.array(vals, dtype=float)
    return round(float(np.mean(arr)), 4), round(float(np.std(arr)), 4)
