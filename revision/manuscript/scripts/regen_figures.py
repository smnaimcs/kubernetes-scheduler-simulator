#!/usr/bin/env python3
"""Regenerate manuscript figures Fig2–Fig8 from processed CSVs (revision rewrite)."""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[3]  # repo root
PROC = ROOT / "fgcs_reviewer_experiments" / "results" / "processed"
OUT = ROOT / "revision" / "manuscript" / "figures"
OUT.mkdir(parents=True, exist_ok=True)


def read(name):
    with open(PROC / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def save(fig, stem):
    for ext in ("png", "pdf"):
        p = OUT / f"{stem}.{ext}"
        fig.savefig(p, dpi=200, bbox_inches="tight")
    print("wrote", stem)
    plt.close(fig)


def fig2_scatter_e3():
    rows = read("E3_ablation.csv")
    fig, ax = plt.subplots(figsize=(7, 5))
    colors = {"a": "#4c72b0", "b": "#55a868", "c": "#c44e52", "d": "#8172b2", "e": "#ccb974"}
    for r in rows:
        x = float(r["fragmentation_rate"])
        y = float(r["active_nodes"])
        ax.scatter(x, y, s=120, c=colors.get(r["variant"], "gray"), zorder=3)
        ax.annotate(r["name"], (x, y), textcoords="offset points", xytext=(6, 4), fontsize=8)
    ax.set_xlabel("Fragmentation rate (%) — E3 seed 42")
    ax.set_ylabel("Active nodes")
    ax.set_title("Fig 2. Consolidation–fragmentation trade-off (E3)")
    ax.grid(True, alpha=0.3)
    # arrow toward desired corner
    ax.annotate("desired:\nlow frag, few nodes", xy=(0.8, 220), fontsize=8, color="0.4")
    save(fig, "Fig2_consolidation_vs_frag_E3")


def fig3_e1():
    rows = read("E1_multiseed.csv")
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.8))
    pairs = [
        ("default_frag", "opt_frag", "Fragmentation (%)"),
        ("default_active_nodes", "opt_active_nodes", "Active nodes"),
        ("default_gpu_util", "opt_gpu_util", "GPU util (%)"),
    ]
    for ax, (d, o, title) in zip(axes, pairs):
        data = [[float(r[d]) for r in rows], [float(r[o]) for r in rows]]
        ax.boxplot(data, tick_labels=["Default", "Proposed"], showmeans=True)
        ax.set_title(title)
        ax.grid(True, axis="y", alpha=0.3)
    fig.suptitle("Fig 3. Multi-seed stability (E1, 5 seeds)")
    fig.tight_layout()
    save(fig, "Fig3_multiseed_E1")


def fig4_e4():
    rows = read("E4_baselines.csv")
    # order for readability
    order = ["NaiveBP", "GPU-Packing", "FGD", "BFE", "BestFit", "our_optimized", "DotProduct", "default"]
    by = {r["baseline"]: r for r in rows}
    labels, frags, nodes = [], [], []
    for k in order:
        if k not in by:
            continue
        r = by[k]
        labels.append("Proposed" if k == "our_optimized" else k)
        frags.append(float(r["frag_mean"]))
        nodes.append(float(r["active_nodes_mean"]))
    x = np.arange(len(labels))
    fig, ax1 = plt.subplots(figsize=(10, 4.2))
    w = 0.35
    b1 = ax1.bar(x - w / 2, frags, w, color="#4c72b0", label="Frag mean (%)")
    ax2 = ax1.twinx()
    b2 = ax2.bar(x + w / 2, nodes, w, color="#dd8452", label="Active nodes")
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, rotation=20, ha="right")
    ax1.set_ylabel("Fragmentation (%)")
    ax2.set_ylabel("Active nodes")
    ax1.set_title("Fig 4. Packing baselines vs proposed (E4, 5-seed means)")
    ax1.legend(handles=[b1, b2], loc="upper left")
    ax1.grid(True, axis="y", alpha=0.3)
    fig.tight_layout()
    save(fig, "Fig4_baselines_E4")


def fig5_e2():
    rows = read("E2_openb_replay.csv")
    labels = [r["scheduler"] for r in rows]
    stranded = [float(r["stranded_free_gpus"]) for r in rows]
    sched = [float(r["pods_scheduled_pct"]) for r in rows]
    util = [float(r["gpu_utilization"]) for r in rows]
    x = np.arange(len(labels))
    w = 0.25
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.bar(x - w, stranded, w, label="Stranded free GPUs (abs)")
    ax.bar(x, sched, w, label="Pods scheduled (%)")
    ax.bar(x + w, util, w, label="GPU util (%)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=15)
    ax.set_title("Fig 5. OpenB 8152-task replay — stranded GPUs + throughput (E2 Fix A)\n"
                 "(Primary frag ratio omitted: saturates to 100% when empty_node_free=0)")
    ax.legend(fontsize=8)
    ax.grid(True, axis="y", alpha=0.3)
    fig.tight_layout()
    save(fig, "Fig5_openb_E2")


def fig6_e2b_d1():
    rows = [r for r in read("E2b_throughput.csv") if r["diagnostic"] in ("baseline", "D1", "D2")]
    # show proposed, D1, D2, FGD, BFE, default
    want = ["proposed", "proposed_D1_gpu_only_weights", "proposed_D2_no_tier", "FGD", "BFE", "default_kube"]
    by = {r["scheduler"]: r for r in rows}
    labels, pcts, rej = [], [], []
    for k in want:
        r = by[k]
        short = {"proposed": "Proposed", "proposed_D1_gpu_only_weights": "D1 GPU-only",
                 "proposed_D2_no_tier": "D2 no-tier", "default_kube": "Default"}.get(k, k)
        labels.append(short)
        pcts.append(float(r["pods_scheduled_pct"]))
        rej.append(int(r["pods_rejected"]))
    x = np.arange(len(labels))
    fig, ax1 = plt.subplots(figsize=(9, 4.2))
    w = 0.35
    ax1.bar(x - w / 2, pcts, w, color="#4c72b0", label="Pods scheduled (%)")
    ax2 = ax1.twinx()
    ax2.bar(x + w / 2, rej, w, color="#c44e52", label="Pods rejected")
    ax1.axhline(85, color="0.4", ls="--", lw=1, label="85% reference")
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, rotation=15)
    ax1.set_ylabel("Pods scheduled (%)")
    ax2.set_ylabel("Rejected count")
    ax1.set_title("Fig 6. Saturated throughput: baseline vs D1/D2 (E2b)")
    ax1.legend(loc="upper left", fontsize=8)
    ax2.legend(loc="upper right", fontsize=8)
    ax1.grid(True, axis="y", alpha=0.3)
    fig.tight_layout()
    save(fig, "Fig6_throughput_E2b_D1")


def fig7_e5():
    rows = [r for r in read("E5_weight_sensitivity.csv") if r["parameter_type"] == "weight"]
    # build heatmap-ish: list settings
    labels = [r["setting"] for r in rows]
    frags = [float(r["frag_rate"]) for r in rows]
    fig, ax = plt.subplots(figsize=(10, 3.8))
    ax.bar(range(len(labels)), frags, color="#8172b2")
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=30, ha="right", fontsize=8)
    ax.set_ylabel("Frag rate (%)")
    ax.set_title("Fig 7. Weight sensitivity (E5); band 2.95–3.88%")
    ax.axhline(2.95, color="0.5", ls=":", lw=1)
    ax.axhline(3.88, color="0.5", ls=":", lw=1)
    ax.grid(True, axis="y", alpha=0.3)
    fig.tight_layout()
    save(fig, "Fig7_sensitivity_E5")


def fig8_e6():
    rows = [r for r in read("E6_churn.csv") if r["experiment"] == "churn_sweep" and r["nodes_failed"] == "1"]
    # one curve family: eviction vs peak frag and restore time
    ev = [float(r["eviction_pct"]) for r in rows]
    peak = [float(r["peak_frag_after_failure"]) for r in rows]
    ttr = [float(r["time_to_restore_ms"]) for r in rows]
    fig, ax1 = plt.subplots(figsize=(7, 4))
    ax1.plot(ev, peak, "o-", color="#4c72b0", label="Peak frag after failure (%)")
    ax2 = ax1.twinx()
    ax2.plot(ev, ttr, "s--", color="#dd8452", label="Time to restore (ms)")
    ax1.set_xlabel("Eviction (%)")
    ax1.set_ylabel("Peak fragmentation (%)")
    ax2.set_ylabel("Restore time (ms)")
    ax1.set_title("Fig 8. Churn recovery (E6; 1 node failed, Poisson)")
    ax1.legend(loc="upper left", fontsize=8)
    ax2.legend(loc="upper right", fontsize=8)
    ax1.grid(True, alpha=0.3)
    fig.tight_layout()
    save(fig, "Fig8_churn_E6")


def fig1_architecture_placeholder():
    """Simple pipeline schematic (redrawn for new Fig 1)."""
    fig, ax = plt.subplots(figsize=(10, 2.8))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 2)
    ax.axis("off")
    boxes = [
        (0.3, "Pod\narrival"),
        (2.0, "Filter\n(can_fit)"),
        (3.7, "Tier\nmatch*"),
        (5.4, "GPU-weighted\nbin-pack"),
        (7.1, "Ceiling\n×0.40"),
        (8.8, "Look-ahead\n+ select"),
    ]
    for x, t in boxes:
        ax.add_patch(plt.Rectangle((x, 0.5), 1.4, 1.0, fill=False, lw=1.5))
        ax.text(x + 0.7, 1.0, t, ha="center", va="center", fontsize=8)
    for i in range(len(boxes) - 1):
        x0 = boxes[i][0] + 1.4
        x1 = boxes[i + 1][0]
        ax.annotate("", xy=(x1, 1.0), xytext=(x0, 1.0),
                    arrowprops=dict(arrowstyle="->", lw=1.2))
    ax.text(5, 0.15, "*tier active only when pod carries gpu_spec (no-op on OpenB; D2)",
            ha="center", fontsize=8, style="italic")
    ax.set_title("Fig 1. Score-plugin pipeline (drop-in kube-scheduler Score extension)")
    save(fig, "Fig1_architecture")


if __name__ == "__main__":
    fig1_architecture_placeholder()
    fig2_scatter_e3()
    fig3_e1()
    fig4_e4()
    fig5_e2()
    fig6_e2b_d1()
    fig7_e5()
    fig8_e6()
    print("all figures done →", OUT)
