#!/usr/bin/env python3
"""
generate_figures.py
-------------------
Reads the experimental CSV/JSON artefacts and generates every figure
referenced by the LaTeX manuscript (F1, F2, F3, F4, F6, F7, F8, F9, F10).

Run:  python generate_figures.py
Outputs land in ./figures/ (created if missing).
"""

import json
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")                     # headless / no display
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

# ----------------------------------------------------------------------
# Configuration
# ----------------------------------------------------------------------
OUTDIR = "figures"
os.makedirs(OUTDIR, exist_ok=True)

# Consistent styling across all figures
plt.rcParams.update({
    "font.family": "serif",
    "font.size": 9,
    "axes.titlesize": 10,
    "axes.labelsize": 9,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "legend.fontsize": 8,
    "figure.dpi": 300,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "axes.grid": True,
    "grid.alpha": 0.3,
    "grid.linestyle": "--",
})

COLOR_DEFAULT = "#4C72B0"   # blue  — K8s default
COLOR_OPT     = "#DD8452"   # orange — optimized


def save(fig, name):
    """Save a figure as PDF (vector, for LaTeX) and close it."""
    path = os.path.join(OUTDIR, name)
    fig.savefig(path, format="pdf")
    plt.close(fig)
    print(f"  wrote {path}")


# ----------------------------------------------------------------------
# Load data
# ----------------------------------------------------------------------
print("Loading data ...")
E1 = pd.read_csv("E1_multiseed.csv")
E1_summary = json.load(open("E1_summary.json"))
E2 = pd.read_csv("E2_ablation.csv")
E3 = pd.read_csv("E3_baselines.csv")
E4 = pd.read_csv("E4_sensitivity.csv")
E5_cdf = json.load(open("E5_cdf.json"))
E5_trace = pd.read_csv("E5_fulltrace.csv")
E6 = pd.read_csv("E6_arrival.csv")
E7 = pd.read_csv("E7_churn.csv")
E8 = pd.read_csv("E8_workload.csv")
F4_utils = json.load(open("F4_node_utils.json"))

# ======================================================================
# F1 — Cluster characterisation (two panels: GPU model share + node tier)
# ======================================================================
print("Generating F1_cluster_characterization.pdf ...")
# Hard-coded from Table 1 of the manuscript (dataset is described in-text,
# not in a CSV, so we reproduce the published distribution here).
node_models = ["G2", "T4", "P100", "V100M16", "G3", "V100M32", "A10"]
node_counts = [549,   404,   134,    55,        39,   30,        2]
node_share  = np.array(node_counts) / sum(node_counts) * 100.0

fig, axes = plt.subplots(1, 2, figsize=(7.16, 2.8))   # full textwidth

# (a) share by model
bars = axes[0].bar(node_models, node_share,
                   color=plt.cm.viridis(np.linspace(0.15, 0.9, len(node_models))))
axes[0].set_ylabel("Cluster share (%)")
axes[0].set_title("(a) GPU node distribution by model share, $N=1{,}213$")
for b, s in zip(bars, node_share):
    axes[0].text(b.get_x() + b.get_width()/2, s + 0.6,
                 f"{s:.1f}%", ha="center", va="bottom", fontsize=7)
axes[0].set_ylim(0, max(node_share) * 1.2)
axes[0].tick_params(axis="x", rotation=30)

# (b) node count per tier (ordered A10 → G2)
order = ["A10", "G3", "V100M32", "V100M16", "P100", "T4", "G2"]
tier_counts = [node_counts[node_models.index(m)] for m in order]
bars2 = axes[1].bar(order, tier_counts,
                    color=plt.cm.plasma(np.linspace(0.15, 0.9, len(order))))
axes[1].set_ylabel("Node count")
axes[1].set_title("(b) Node count per GPU tier (highest $\\to$ lowest)")
for b, c in zip(bars2, tier_counts):
    axes[1].text(b.get_x() + b.get_width()/2, c + 6, str(c),
                 ha="center", va="bottom", fontsize=7)
axes[1].set_yscale("log")
axes[1].set_ylim(1, max(tier_counts) * 2)
axes[1].tick_params(axis="x", rotation=30)

fig.tight_layout()
save(fig, "F1_cluster_characterization.pdf")


# ======================================================================
# F2 — Pipeline diagram (schematic, no data)
# ======================================================================
print("Generating F2_pipeline_diagram.pdf ...")
fig, ax = plt.subplots(figsize=(7.16, 2.6))
ax.axis("off")

stages = [
    ("Pod\narrival",       "#B0BEC5"),
    ("Filter\n(unchanged)", "#90CAF9"),
    ("Tier\nmatching",     "#A5D6A7"),
    ("GPU-weighted\nbin-packing", "#FFE082"),
    ("Ceiling\nguard",     "#FFAB91"),
    ("Look-ahead\nanti-frag.", "#CE93D8"),
    ("Select\n(deterministic)", "#80CBC4"),
]
x = 0.5
widths = 1.3
gap = 0.35
y = 0.5
for i, (label, color) in enumerate(stages):
    cx = x + i * (widths + gap)
    ax.add_patch(plt.Rectangle((cx, y - 0.35), widths, 0.7,
                               facecolor=color, edgecolor="black",
                               linewidth=0.8, zorder=2))
    ax.text(cx + widths/2, y, label, ha="center", va="center",
            fontsize=7.5, zorder=3)
    if i < len(stages) - 1:
        ax.annotate("", xy=(cx + widths + gap, y),
                    xytext=(cx + widths, y),
                    arrowprops=dict(arrowstyle="->", lw=1.0))
ax.set_xlim(0, x + len(stages) * (widths + gap))
ax.set_ylim(0, 1)
ax.set_title("Optimised GPU-aware scheduling pipeline")
fig.tight_layout()
save(fig, "F2_pipeline_diagram.pdf")


# ======================================================================
# F3 — Five-seed head-to-head with error bars
# ======================================================================
print("Generating F3_head_to_head_errorbars.pdf ...")
metrics = [
    ("Fragmentation\nrate (%)", "default_frag", "opt_frag", "frag"),
    ("Active nodes\nused",      "default_active_nodes", "opt_active_nodes", "nodes"),
    ("Scheduling\nlatency (ms)", "default_latency_ms", "opt_latency_ms", "lat"),
]
fig, axes = plt.subplots(1, 3, figsize=(7.16, 2.6))
xpos = np.arange(len(E1))
labels = [f"seed {s}" for s in E1["seed"]]
for ax, (title, dcol, ocol, key) in zip(axes, metrics):
    d_mean = E1[dcol].mean(); d_std = E1[dcol].std()
    o_mean = E1[ocol].mean(); o_std = E1[ocol].std()
    bars = ax.bar([0, 1], [d_mean, o_mean],
                  yerr=[d_std, o_std], capsize=4,
                  color=[COLOR_DEFAULT, COLOR_OPT],
                  edgecolor="black", linewidth=0.6)
    ax.set_xticks([0, 1]); ax.set_xticklabels(["Default", "Ours"])
    ax.set_title(title)
    for b, m in zip(bars, [d_mean, o_mean]):
        ax.text(b.get_x() + b.get_width()/2, b.get_height() * 1.02,
                f"{m:.2f}", ha="center", va="bottom", fontsize=7)
    ax.set_ylim(0, max(d_mean + d_std, o_mean + o_std) * 1.25)
fig.suptitle("Five-seed head-to-head comparison (mean $\\pm$ std)", y=1.03)
fig.tight_layout()
save(fig, "F3_head_to_head_errorbars.pdf")


# ======================================================================
# F4 — Node utilisation histograms (default vs optimised)
# ======================================================================
print("Generating F4_utilization_histograms.pdf ...")
d_utils = np.array(F4_utils["default_utils"], dtype=float)
o_utils = np.array(F4_utils["opt_utils"], dtype=float)

fig, axes = plt.subplots(1, 2, figsize=(7.16, 2.8), sharey=True)
bins = np.linspace(0, 100, 21)
axes[0].hist(d_utils, bins=bins, color=COLOR_DEFAULT,
             edgecolor="black", linewidth=0.4)
axes[0].axvline(d_utils.mean(), color="black", linestyle="--", linewidth=1,
                label=f"mean = {d_utils.mean():.1f}%")
axes[0].set_title("(a) K8s default scheduler")
axes[0].set_xlabel("Node GPU utilisation (%)")
axes[0].set_ylabel("Number of nodes")
axes[0].legend(loc="upper right")

axes[1].hist(o_utils, bins=bins, color=COLOR_OPT,
             edgecolor="black", linewidth=0.4)
axes[1].axvline(o_utils.mean(), color="black", linestyle="--", linewidth=1,
                label=f"mean = {o_utils.mean():.1f}%")
axes[1].set_title("(b) Optimised GPU-aware scheduler")
axes[1].set_xlabel("Node GPU utilisation (%)")
axes[1].legend(loc="upper right")

fig.suptitle("Node utilisation distribution histograms", y=1.02)
fig.tight_layout()
save(fig, "F4_utilization_histograms.pdf")


# ======================================================================
# F6 — Ablation waterfall
# ======================================================================
print("Generating F6_ablation_waterfall.pdf ...")
# E2 has: V0 Default, V1 Bin-Packing Only, V2 BP+Tier, V3 BP+Look-Ahead, V4 Full
abl = E2.copy()
abl["short"] = ["Default", "BP only", "BP+Tier", "BP+LA", "Full\nstack"]
fig, ax = plt.subplots(figsize=(3.5, 3.0))
bars = ax.bar(abl["short"], abl["fragmentation_rate"],
              color=plt.cm.RdYlGn_r(np.linspace(0.15, 0.85, len(abl))),
              edgecolor="black", linewidth=0.6)
for b, v in zip(bars, abl["fragmentation_rate"]):
    ax.text(b.get_x() + b.get_width()/2, v + 0.6, f"{v:.2f}",
            ha="center", va="bottom", fontsize=7)
ax.set_ylabel("Fragmentation rate (%)")
ax.set_title("Ablation study")
ax.set_ylim(0, max(abl["fragmentation_rate"]) * 1.2)
ax.tick_params(axis="x", rotation=0)
fig.tight_layout()
save(fig, "F6_ablation_waterfall.pdf")


# ======================================================================
# F7 — Baseline comparison (frag rate across all methods)
# ======================================================================
print("Generating F7_baseline_comparison.pdf ...")
base = E3.copy()
base["label"] = base["baseline"].replace({
    "default": "Default\n(LeastAlloc)",
    "our_optimized": "Ours\n(optimized)",
})
fig, ax = plt.subplots(figsize=(3.5, 3.0))
colors = [COLOR_DEFAULT if b == "default"
          else COLOR_OPT if b == "our_optimized"
          else "#7F7F7F" for b in base["baseline"]]
bars = ax.bar(base["label"], base["frag_mean"], yerr=base["frag_std"],
              capsize=3, color=colors, edgecolor="black", linewidth=0.6)
for b, v in zip(bars, base["frag_mean"]):
    ax.text(b.get_x() + b.get_width()/2, v + 0.8, f"{v:.2f}",
            ha="center", va="bottom", fontsize=7)
ax.set_ylabel("Fragmentation rate (%)")
ax.set_title("Fragmentation vs. packing baselines")
ax.tick_params(axis="x", rotation=20)
ax.set_ylim(0, max(base["frag_mean"] + base["frag_std"]) * 1.2)
fig.tight_layout()
save(fig, "F7_baseline_comparison.pdf")


# ======================================================================
# F8 — Parameter sensitivity heatmaps
# ======================================================================
print("Generating F8_sensitivity_heatmap.pdf ...")
fig, axes = plt.subplots(1, 3, figsize=(7.16, 2.6))

# (a) weight sweep
w = E4[E4["parameter_type"] == "weight"].copy()
w["weights"] = w["setting"].str.replace("(", "").str.replace(")", "")
w = w.sort_values("setting")
im1 = axes[0].scatter(w["active_nodes"], w["frag_rate"],
                      c=w["latency_ms"], cmap="viridis", s=60,
                      edgecolor="black", linewidth=0.5)
for _, r in w.iterrows():
    axes[0].annotate(r["weights"], (r["active_nodes"], r["frag_rate"]),
                     fontsize=6, xytext=(3, 3), textcoords="offset points")
axes[0].set_xlabel("Active nodes")
axes[0].set_ylabel("Frag. rate (%)")
axes[0].set_title("(a) GPU/CPU/Mem weight sweep")
plt.colorbar(im1, ax=axes[0], label="Latency (ms)")

# (b) ceiling sweep
c = E4[E4["parameter_type"] == "ceiling"].copy()
c["thr"] = c["setting"].str.replace("%", "").astype(float)
c = c.sort_values("thr")
ax2 = axes[1]
ax2.plot(c["thr"], c["frag_rate"], "o-", color=COLOR_DEFAULT, label="Frag. rate")
ax2.set_xlabel("Ceiling threshold (%)")
ax2.set_ylabel("Frag. rate (%)", color=COLOR_DEFAULT)
ax2.tick_params(axis="y", labelcolor=COLOR_DEFAULT)
ax2b = ax2.twinx()
ax2b.plot(c["thr"], c["active_nodes"], "s--", color=COLOR_OPT, label="Active nodes")
ax2b.set_ylabel("Active nodes", color=COLOR_OPT)
ax2b.tick_params(axis="y", labelcolor=COLOR_OPT)
ax2.set_title("(b) Utilisation ceiling sweep")

# (c) penalty sweep
p = E4[E4["parameter_type"] == "penalty"].copy()
p["val"] = p["setting"].astype(float)
p = p.sort_values("val")
ax3 = axes[2]
ax3.plot(p["val"], p["frag_rate"], "o-", color=COLOR_DEFAULT, label="Frag. rate")
ax3.set_xlabel("Penalty multiplier")
ax3.set_ylabel("Frag. rate (%)", color=COLOR_DEFAULT)
ax3.tick_params(axis="y", labelcolor=COLOR_DEFAULT)
ax3b = ax3.twinx()
ax3b.plot(p["val"], p["active_nodes"], "s--", color=COLOR_OPT, label="Active nodes")
ax3b.set_ylabel("Active nodes", color=COLOR_OPT)
ax3b.tick_params(axis="y", labelcolor=COLOR_OPT)
ax3.set_title("(c) Penalty multiplier sweep")

fig.suptitle("Parameter sensitivity analysis (Alibaba OpenB trace)", y=1.03)
fig.tight_layout()
save(fig, "F8_sensitivity_heatmap.pdf")


# ======================================================================
# F9 — Full trace replay (two panels: frag over time + CDF of GPU util)
# ======================================================================
print("Generating F9_fulltrace_timeseries.pdf ...")
fig, axes = plt.subplots(1, 2, figsize=(7.16, 2.8))

# (a) fragmentation over scheduling sequence
axes[0].plot(E5_trace["step"], E5_trace["default_frag"],
             color=COLOR_DEFAULT, label="Default")
axes[0].plot(E5_trace["step"], E5_trace["opt_frag"],
             color=COLOR_OPT, label="Ours (optimized)")
axes[0].set_xlabel("Scheduling step (tasks)")
axes[0].set_ylabel("Fragmentation rate (%)")
axes[0].set_title("(a) Rolling fragmentation rate over trace")
axes[0].legend(loc="center right")

# (b) CDF of active-node GPU utilisation
d = np.sort(np.array(E5_cdf["default_utils"], dtype=float))
o = np.sort(np.array(E5_cdf["opt_utils"], dtype=float))
d = d[~np.isnan(d)]; o = o[~np.isnan(o)]
axes[1].plot(d, np.arange(1, len(d)+1)/len(d),
             color=COLOR_DEFAULT, label="Default")
axes[1].plot(o, np.arange(1, len(o)+1)/len(o),
             color=COLOR_OPT, label="Ours (optimized)")
axes[1].set_xlabel("Node GPU utilisation (%)")
axes[1].set_ylabel("CDF")
axes[1].set_title("(b) CDF of active-node GPU utilisation")
axes[1].legend(loc="lower right")
axes[1].set_xlim(0, 100)
axes[1].yaxis.set_major_formatter(PercentFormatter(1.0))

fig.tight_layout()
save(fig, "F9_fulltrace_timeseries.pdf")


# ======================================================================
# F10 — Workload composition (synthetic vs real trace)
# ======================================================================
print("Generating F10_workload_histogram.pdf ...")
# Synthetic 500-pod distribution from Table 2 of the manuscript
synth_labels = ["0\n(CPU-only)", "1", "2", "4", "8"]
synth_counts = [45, 157, 111, 126, 61]
synth_pct    = np.array(synth_counts) / sum(synth_counts) * 100.0

# Real OpenB trace from E8_workload.csv
real = E8.set_index("gpu_request")
real_order = ["CPU-only", "1", "2", "4", "8"]
real_pct = [real.loc[k, "pct"] if k in real.index else 0.0 for k in real_order]

x = np.arange(len(real_order))
width = 0.38
fig, ax = plt.subplots(figsize=(3.5, 3.0))
b1 = ax.bar(x - width/2, synth_pct, width,
            color=COLOR_DEFAULT, edgecolor="black", linewidth=0.5,
            label="Synthetic (500 pods)")
b2 = ax.bar(x + width/2, real_pct, width,
            color=COLOR_OPT, edgecolor="black", linewidth=0.5,
            label="Real OpenB (8,152 tasks)")
for bars in (b1, b2):
    for b in bars:
        h = b.get_height()
        ax.text(b.get_x() + b.get_width()/2, h + 0.7,
                f"{h:.1f}", ha="center", va="bottom", fontsize=6.5)
ax.set_xticks(x)
ax.set_xticklabels(["0\n(CPU)", "1", "2", "4", "8"])
ax.set_xlabel("GPU request size")
ax.set_ylabel("Share of tasks (%)")
ax.set_title("GPU request-size distribution")
ax.legend(loc="upper right", fontsize=7)
ax.set_ylim(0, 100)
fig.tight_layout()
save(fig, "F10_workload_histogram.pdf")


# ======================================================================
# Bonus figures (not referenced in manuscript but useful for review)
# ======================================================================
print("Generating bonus figures ...")

# Arrival-pattern robustness
fig, ax = plt.subplots(figsize=(3.5, 2.6))
x = np.arange(len(E6)); w = 0.35
ax.bar(x - w/2, E6["default_latency_ms"], w, color=COLOR_DEFAULT,
       edgecolor="black", linewidth=0.5, label="Default")
ax.bar(x + w/2, E6["opt_latency_ms"], w, color=COLOR_OPT,
       edgecolor="black", linewidth=0.5, label="Ours")
ax.set_xticks(x); ax.set_xticklabels(E6["pattern"])
ax.set_ylabel("Scheduling latency (ms)")
ax.set_title("Robustness to arrival pattern")
ax.legend(fontsize=7)
fig.tight_layout()
save(fig, "bonus_arrival_patterns.pdf")

# Churn & recovery
fig, ax = plt.subplots(figsize=(3.5, 2.6))
ax.plot(E7["churn_rate_pct"], E7["post_eviction_frag_rate"], "o-",
        color="#C44E52", label="Post-eviction")
ax.plot(E7["churn_rate_pct"], E7["final_frag_rate"], "s--",
        color=COLOR_OPT, label="Final (recovered)")
ax.axhline(E7["initial_frag_rate"].iloc[0], color="gray",
           linestyle=":", label="Initial")
ax.set_xlabel("Churn rate (%)")
ax.set_ylabel("Fragmentation rate (%)")
ax.set_title("Churn and recovery")
ax.legend(fontsize=7)
fig.tight_layout()
save(fig, "bonus_churn_recovery.pdf")


print("\nAll figures written to ./figures/")
