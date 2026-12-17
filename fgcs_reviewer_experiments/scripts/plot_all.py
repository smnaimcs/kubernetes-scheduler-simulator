#!/usr/bin/env python3
"""Plotting for E1–E10 reviewer experiments. Saves PNG + PDF under plots/."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import PROCESSED, RAW, PLOTS, savefig, read_csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def plot_E1():
    rows = read_csv(PROCESSED / "E1_multiseed.csv")
    if not rows:
        return
    seeds = [r["seed"] for r in rows]
    fig, axes = plt.subplots(1, 4, figsize=(14, 3.5))
    metrics = [
        ("default_frag", "opt_frag", "Fragmentation (%)"),
        ("default_latency_ms", "opt_latency_ms", "Latency (ms)"),
        ("default_gpu_util", "opt_gpu_util", "GPU util (%)"),
        ("default_active_nodes", "opt_active_nodes", "Active nodes"),
    ]
    for ax, (dkey, okey, title) in zip(axes, metrics):
        data = [[float(r[dkey]) for r in rows], [float(r[okey]) for r in rows]]
        ax.boxplot(data, labels=["Default", "Proposed"], showmeans=True)
        ax.set_title(title)
        ax.grid(True, axis="y", alpha=0.3)
    fig.suptitle("E1 Multi-seed evaluation")
    fig.tight_layout()
    savefig(fig, "E1_multiseed_boxplot")
    plt.close(fig)


def plot_E2():
    rows = read_csv(PROCESSED / "E2_openb_replay.csv")
    if not rows:
        return
    labels = [r["scheduler"] for r in rows]
    frags = [float(r["fragmentation_rate"]) for r in rows]
    utils = [float(r["gpu_utilization"]) for r in rows]
    stranded = [float(r.get("stranded_free_gpus") or 0) for r in rows]
    stranded_cap = [float(r.get("frag_stranded_over_capacity") or 0) for r in rows]

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    x = np.arange(len(labels))
    w = 0.35
    axes[0].bar(x - w / 2, frags, w, label="Frag ratio (partial/free %)")
    axes[0].bar(x + w / 2, utils, w, label="GPU util (%)")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(labels, rotation=15)
    axes[0].legend(fontsize=8)
    axes[0].set_title("E2 OpenB — ratio frag + util")
    axes[0].grid(True, axis="y", alpha=0.3)

    axes[1].bar(x - w / 2, stranded, w, label="Stranded free GPUs (abs)")
    axes[1].bar(x + w / 2, stranded_cap, w, label="Stranded / capacity (%)")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(labels, rotation=15)
    axes[1].legend(fontsize=8)
    axes[1].set_title("E2 Fix A — absolute stranded (saturation-safe)")
    axes[1].grid(True, axis="y", alpha=0.3)

    fig.suptitle("E2 OpenB replay (≥8000 tasks)")
    fig.tight_layout()
    savefig(fig, "E2_openb_comparison")
    plt.close(fig)


def plot_E3():
    rows = read_csv(PROCESSED / "E3_ablation.csv")
    if not rows:
        return
    labels = [r["variant"] + ": " + r["name"] for r in rows]
    frags = [float(r["fragmentation_rate"]) for r in rows]
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.bar(range(len(labels)), frags, color=["#4c72b0", "#55a868", "#c44e52", "#8172b2", "#ccb974"])
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=20, ha="right")
    ax.set_ylabel("Fragmentation rate (%)")
    ax.set_title("E3 Ablation")
    ax.grid(True, axis="y", alpha=0.3)
    fig.tight_layout()
    savefig(fig, "E3_ablation_bar")
    plt.close(fig)


def plot_E4():
    rows = read_csv(PROCESSED / "E4_baselines.csv")
    if not rows:
        return
    labels = [r["baseline"] for r in rows]
    means = [float(r["frag_mean"]) for r in rows]
    stds = [float(r["frag_std"]) for r in rows]
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.bar(range(len(labels)), means, yerr=stds, capsize=4)
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=25, ha="right")
    ax.set_ylabel("Fragmentation rate (%)")
    ax.set_title("E4 Packing baselines (mean±std)")
    ax.grid(True, axis="y", alpha=0.3)
    fig.tight_layout()
    savefig(fig, "E4_baselines_bar")
    plt.close(fig)


def plot_E5():
    rows = read_csv(PROCESSED / "E5_weight_sensitivity.csv")
    if not rows:
        return
    # Heatmap for weight grid
    wrows = [r for r in rows if r["parameter_type"] == "weight"]
    gpu_vals = sorted({float(r["w_gpu"]) for r in wrows})
    cpu_vals = sorted({float(r["w_cpu"]) for r in wrows})
    mat = np.full((len(cpu_vals), len(gpu_vals)), np.nan)
    for r in wrows:
        i = cpu_vals.index(float(r["w_cpu"]))
        j = gpu_vals.index(float(r["w_gpu"]))
        mat[i, j] = float(r["frag_rate"])
    fig, ax = plt.subplots(figsize=(5, 4))
    im = ax.imshow(mat, cmap="viridis_r", aspect="auto")
    ax.set_xticks(range(len(gpu_vals)))
    ax.set_xticklabels([f"{v:.2f}" for v in gpu_vals])
    ax.set_yticks(range(len(cpu_vals)))
    ax.set_yticklabels([f"{v:.2f}" for v in cpu_vals])
    ax.set_xlabel("w_gpu")
    ax.set_ylabel("w_cpu")
    ax.set_title("E5 Weight sensitivity (frag %)")
    fig.colorbar(im, ax=ax, fraction=0.046)
    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            if not np.isnan(mat[i, j]):
                ax.text(j, i, f"{mat[i,j]:.2f}", ha="center", va="center", color="w", fontsize=8)
    fig.tight_layout()
    savefig(fig, "E5_weight_sensitivity_heatmap")
    plt.close(fig)

    # Ceiling / penalty
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.5))
    for ax, ptype, title in zip(axes, ["ceiling", "penalty"], ["Ceiling", "Penalty"]):
        sub = [r for r in rows if r["parameter_type"] == ptype]
        ax.plot([r["setting"] for r in sub], [float(r["frag_rate"]) for r in sub], marker="o")
        ax.set_title(f"E5 {title} sensitivity")
        ax.set_ylabel("Frag rate (%)")
        ax.grid(True, alpha=0.3)
    fig.tight_layout()
    savefig(fig, "E5_ceiling_sensitivity")
    plt.close(fig)


def plot_E6():
    curve_path = RAW / "E6_recovery_curves.json"
    if not curve_path.exists():
        return
    curves = json.loads(curve_path.read_text())
    fig, ax = plt.subplots(figsize=(8, 4))
    for key in sorted(curves.keys()):
        if not key.startswith("evict10"):
            continue
        c = curves[key]
        ax.plot([p["t"] for p in c], [p["frag"] for p in c], label=key)
    ax.set_xlabel("Replacement pods scheduled")
    ax.set_ylabel("Fragmentation rate (%)")
    ax.set_title("E6 Recovery curves (10% eviction)")
    ax.legend(fontsize=7)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    savefig(fig, "E6_recovery_curve")
    plt.close(fig)


def plot_E7():
    rows = read_csv(PROCESSED / "E7_workload_distribution.csv")
    if not rows:
        return
    workloads = sorted({r["workload"] for r in rows})
    gpu_keys = ["0", "1", "2", "4", "8", "other"]
    fig, ax = plt.subplots(figsize=(8, 4))
    x = np.arange(len(gpu_keys))
    w = 0.35
    for i, wl in enumerate(workloads):
        counts = []
        for g in gpu_keys:
            match = [r for r in rows if r["workload"] == wl and r["gpu_request"] == g]
            counts.append(int(match[0]["count"]) if match else 0)
        ax.bar(x + (i - 0.5) * w, counts, w, label=wl)
    ax.set_xticks(x)
    ax.set_xticklabels(gpu_keys)
    ax.set_xlabel("GPU request")
    ax.set_ylabel("Count")
    ax.set_title("E7 GPU request histogram")
    ax.legend()
    ax.grid(True, axis="y", alpha=0.3)
    fig.tight_layout()
    savefig(fig, "E7_gpu_request_hist")
    plt.close(fig)


def main():
    PLOTS.mkdir(parents=True, exist_ok=True)
    plot_E1()
    plot_E2()
    plot_E3()
    plot_E4()
    plot_E5()
    plot_E6()
    plot_E7()
    print("All plots generated.")


if __name__ == "__main__":
    main()
