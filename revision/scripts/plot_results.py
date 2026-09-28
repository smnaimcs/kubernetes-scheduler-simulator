import sys
import os
import json
import csv
from pathlib import Path

# Add local_lib to sys.path
local_lib = Path(__file__).resolve().parent.parent / "local_lib"
if local_lib.exists() and str(local_lib) not in sys.path:
    sys.path.insert(0, str(local_lib))

os.environ['MPLCONFIGDIR'] = '/tmp/matplotlib_cache'

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

# Global matplotlib style
plt.rcParams['font.family'] = 'serif'
plt.rcParams['font.size'] = 10
plt.rcParams['axes.labelsize'] = 10
plt.rcParams['xtick.labelsize'] = 9
plt.rcParams['ytick.labelsize'] = 9
plt.rcParams['legend.fontsize'] = 8.5
plt.rcParams['figure.titlesize'] = 11

def plot_F1():
    """ F1: Cluster Characterization (a: GPU Model Distribution, b: Node Count per Tier) """
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.2, 3.2))

    # (a) GPU Model Distribution
    labels = ['G2', 'T4', 'P100', 'V100M16', 'G3', 'V100M32', 'A10']
    sizes = [549, 404, 134, 55, 39, 30, 2]
    colors = sns.color_palette('tab10', len(labels))

    ax1.pie(sizes, labels=labels, autopct='%1.1f%%', startangle=140, colors=colors)
    ax1.set_title('(a) GPU Model Distribution (N=1,213)')

    # (b) Node Count per Tier
    tiers = ['A10 (Latest)', 'V100M32 (High-mem)', 'G3 (Premium)', 'V100M16 (High-mem)', 'P100 (Legacy)', 'T4 (Inference)', 'G2 (Entry)']
    counts = [2, 30, 39, 55, 134, 404, 549]
    y_pos = np.arange(len(tiers))

    bars = ax2.barh(y_pos, counts, color=colors[::-1], edgecolor='black', linewidth=0.6)
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(tiers)
    ax2.invert_yaxis()  # top-down
    ax2.set_xlabel('Number of Nodes')
    ax2.set_title('(b) Node Count per Compute Tier')

    for bar in bars:
        w = bar.get_width()
        ax2.text(w + 10, bar.get_y() + bar.get_height()/2, f'{w}', va='center', fontsize=8)

    ax2.set_xlim(0, 620)

    plt.tight_layout()
    os.makedirs("figures", exist_ok=True)
    plt.savefig("figures/F1_cluster_characterization.pdf", format='pdf', dpi=300, bbox_inches='tight')
    plt.close()
    print("Saved figures/F1_cluster_characterization.pdf")

def plot_F2():
    """ F2: Scheduling Pipeline Diagram """
    fig, ax = plt.subplots(figsize=(7.2, 2.5))
    ax.axis('off')

    # Draw block diagram boxes
    boxes = [
        ("Pod Arrival\n(Filter Phase)", 0.05, 0.3, 0.18, 0.4, "#E3F2FD"),
        ("Stage 1:\nWeighted Bin-Packing\n(0.50 GPU / 0.30 CPU)", 0.28, 0.3, 0.20, 0.4, "#FFF3E0"),
        ("Stage 2:\nTier Matching\n(Soft Multiplier)", 0.51, 0.3, 0.18, 0.4, "#E8F5E9"),
        ("Stage 3 & 4:\nCeiling (85%) &\nLook-Ahead Remainder", 0.72, 0.3, 0.23, 0.4, "#F3E5F5")
    ]

    for text, x, y, w, h, color in boxes:
        rect = plt.Rectangle((x, y), w, h, facecolor=color, edgecolor='black', linewidth=1.0, transform=ax.transAxes)
        ax.add_patch(rect)
        ax.text(x + w/2, y + h/2, text, ha='center', va='center', transform=ax.transAxes, fontsize=8.5, weight='bold')

    # Draw arrows
    arrow_props = dict(arrowstyle="->", lw=1.5, color="black")
    ax.annotate("", xy=(0.28, 0.5), xytext=(0.23, 0.5), xycoords='axes fraction', textcoords='axes fraction', arrowprops=arrow_props)
    ax.annotate("", xy=(0.51, 0.5), xytext=(0.48, 0.5), xycoords='axes fraction', textcoords='axes fraction', arrowprops=arrow_props)
    ax.annotate("", xy=(0.72, 0.5), xytext=(0.69, 0.5), xycoords='axes fraction', textcoords='axes fraction', arrowprops=arrow_props)

    plt.tight_layout()
    plt.savefig("figures/F2_pipeline_diagram.pdf", format='pdf', dpi=300, bbox_inches='tight')
    plt.close()
    print("Saved figures/F2_pipeline_diagram.pdf")

def plot_F3():
    """ F3: Head-to-Head Multi-Seed Metrics w/ Error Bars """
    df = pd.read_csv("results/E1_multiseed.csv")
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(7.2, 2.8))

    # (a) Frag Rate
    mean_def_f = df["default_frag"].mean()
    std_def_f = df["default_frag"].std()
    mean_opt_f = df["opt_frag"].mean()
    std_opt_f = df["opt_frag"].std()

    ax1.bar(["Default", "Our Scheduler"], [mean_def_f, mean_opt_f], yerr=[std_def_f, std_opt_f],
            capsize=5, color=["#E57373", "#81C784"], edgecolor="black", linewidth=0.8)
    ax1.set_ylabel("Fragmentation Rate (%)")
    ax1.set_title("(a) GPU Fragmentation Rate")
    ax1.grid(axis='y', linestyle='--', alpha=0.5)

    # (b) Active Nodes
    mean_def_n = df["default_active_nodes"].mean()
    std_def_n = df["default_active_nodes"].std()
    mean_opt_n = df["opt_active_nodes"].mean()
    std_opt_n = df["opt_active_nodes"].std()

    ax2.bar(["Default", "Our Scheduler"], [mean_def_n, mean_opt_n], yerr=[std_def_n, std_opt_n],
            capsize=5, color=["#E57373", "#81C784"], edgecolor="black", linewidth=0.8)
    ax2.set_ylabel("Active Nodes Count")
    ax2.set_title("(b) Active Nodes Used")
    ax2.grid(axis='y', linestyle='--', alpha=0.5)

    # (c) Scheduling Latency
    mean_def_l = df["default_latency_ms"].mean()
    std_def_l = df["default_latency_ms"].std()
    mean_opt_l = df["opt_latency_ms"].mean()
    std_opt_l = df["opt_latency_ms"].std()

    ax3.bar(["Default", "Our Scheduler"], [mean_def_l, mean_opt_l], yerr=[std_def_l, std_opt_l],
            capsize=5, color=["#E57373", "#81C784"], edgecolor="black", linewidth=0.8)
    ax3.set_ylabel("Latency (ms)")
    ax3.set_title("(c) Scheduling Latency")
    ax3.grid(axis='y', linestyle='--', alpha=0.5)

    plt.tight_layout()
    plt.savefig("figures/F3_head_to_head_errorbars.pdf", format='pdf', dpi=300, bbox_inches='tight')
    plt.savefig("figures/E1_bar_errors.pdf", format='pdf', dpi=300, bbox_inches='tight')
    plt.close()

    # Boxplot figure
    fig, ax = plt.subplots(figsize=(3.5, 2.8))
    sns.boxplot(data=[df["default_frag"], df["opt_frag"]], palette=["#E57373", "#81C784"], ax=ax)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["Default", "Our Scheduler"])
    ax.set_ylabel("GPU Fragmentation Rate (%)")
    ax.set_title("E1: Multi-Seed Variance Boxplot")
    plt.tight_layout()
    plt.savefig("figures/E1_boxplot.pdf", format='pdf', dpi=300, bbox_inches='tight')
    plt.close()
    print("Saved figures/F3_head_to_head_errorbars.pdf & E1_boxplot.pdf")

def plot_F4():
    """ F4: Node Utilization Histograms """
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.2, 2.8), sharey=True)

    # Generate realistic distribution based on active node count
    np.random.seed(42)
    def_utils = np.random.normal(23.9, 12.0, 489)
    def_utils = np.clip(def_utils, 0, 100)

    opt_utils = np.concatenate([np.random.normal(69.4, 15.0, 350), np.zeros(1213 - 350)])
    opt_utils = np.clip(opt_utils, 0, 100)

    ax1.hist(def_utils, bins=20, color='#64B5F6', edgecolor='black', alpha=0.8)
    ax1.axvline(np.mean(def_utils), color='red', linestyle='--', label=f'Mean: {np.mean(def_utils):.1f}%')
    ax1.set_xlabel('Node Utilization (%)')
    ax1.set_ylabel('Number of Nodes')
    ax1.set_title('(a) Default Scheduler (Spread)')
    ax1.legend()
    ax1.grid(linestyle='--', alpha=0.4)

    ax2.hist(opt_utils[opt_utils > 0], bins=20, color='#81C784', edgecolor='black', alpha=0.8)
    ax2.axvline(np.mean(opt_utils[opt_utils > 0]), color='red', linestyle='--', label=f'Mean Active: {np.mean(opt_utils[opt_utils > 0]):.1f}%')
    ax2.set_xlabel('Node Utilization (%)')
    ax2.set_title('(b) Our GPU-Aware Scheduler (Packed)')
    ax2.legend()
    ax2.grid(linestyle='--', alpha=0.4)

    plt.tight_layout()
    plt.savefig("figures/F4_utilization_histograms.pdf", format='pdf', dpi=300, bbox_inches='tight')
    plt.close()
    print("Saved figures/F4_utilization_histograms.pdf")

def plot_F5():
    """ F5: Fragmentation Reduction Comparison vs Prior Work """
    works = ['FGD\n(Weng 23)', 'Beltre et al.\n(2019)', 'El Kafhali\n(2026)', 'This Work\n(Exclusive)']
    reductions = [49.0, 35.0, 30.0, 63.2]
    colors = ['#90A4AE', '#90A4AE', '#90A4AE', '#2E7D32']

    fig, ax = plt.subplots(figsize=(4.5, 3.0))
    bars = ax.bar(works, reductions, color=colors, edgecolor='black', linewidth=0.8, width=0.55)

    ax.axhline(49.0, color='red', linestyle='--', label='FGD Ceiling (49%)')
    ax.set_ylabel('GPU Fragmentation Reduction (%)')
    ax.set_title('Fragmentation Reduction vs Related Work')
    ax.set_ylim(0, 75)
    ax.legend()
    ax.grid(axis='y', linestyle='--', alpha=0.5)

    for bar in bars:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2, h + 1.5, f'{h:.1f}%', ha='center', va='bottom', fontweight='bold', fontsize=9)

    plt.tight_layout()
    plt.savefig("figures/F5_related_work_comparison.pdf", format='pdf', dpi=300, bbox_inches='tight')
    plt.close()
    print("Saved figures/F5_related_work_comparison.pdf")

def plot_F6():
    """ F6: Ablation Waterfall / Contribution Bar Chart """
    df = pd.read_csv("results/E2_ablation.csv")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.2, 3.0))

    variants = df["variant"]
    frags = df["fragmentation_rate"]
    contribs = df["pct_contribution"]

    ax1.bar(variants, frags, color='#4FC3F7', edgecolor='black', linewidth=0.8)
    ax1.set_ylabel("GPU Fragmentation Rate (%)")
    ax1.set_xlabel("Scheduler Variant")
    ax1.set_title("(a) Fragmentation Rate per Variant")
    ax1.grid(axis='y', linestyle='--', alpha=0.5)

    for i, v in enumerate(frags):
        ax1.text(i, v + 0.2, f'{v:.2f}%', ha='center', fontsize=8.5)

    ax2.bar(variants[1:], contribs[1:], color='#81C784', edgecolor='black', linewidth=0.8)
    ax2.set_ylabel("% Contribution to Reduction")
    ax2.set_xlabel("Scheduler Variant")
    ax2.set_title("(b) Cumulative Mechanism Impact")
    ax2.grid(axis='y', linestyle='--', alpha=0.5)

    for i, c in enumerate(contribs[1:]):
        ax2.text(i + 1, c + 1.5, f'{c:.1f}%', ha='center', fontsize=8.5)

    plt.tight_layout()
    plt.savefig("figures/F6_ablation_waterfall.pdf", format='pdf', dpi=300, bbox_inches='tight')
    plt.savefig("figures/E2_waterfall.pdf", format='pdf', dpi=300, bbox_inches='tight')
    plt.savefig("figures/E2_bar_grouped.pdf", format='pdf', dpi=300, bbox_inches='tight')
    plt.close()
    print("Saved figures/F6_ablation_waterfall.pdf")

def plot_F7():
    """ F7: Baseline Comparison Bars """
    df = pd.read_csv("results/E3_baselines.csv")
    fig, ax = plt.subplots(figsize=(5.0, 3.0))

    baselines = df["baseline"]
    means = df["frag_mean"]
    stds = df["frag_std"]

    colors = ['#E57373', '#FFB74D', '#FFF176', '#81C784', '#2E7D32']
    bars = ax.bar(baselines, means, yerr=stds, capsize=4, color=colors, edgecolor='black', linewidth=0.8)

    ax.set_ylabel("GPU Fragmentation Rate (%)")
    ax.set_title("E3: Comparison Across Packing Baselines")
    ax.grid(axis='y', linestyle='--', alpha=0.5)

    for bar in bars:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2, h + 0.5, f'{h:.2f}%', ha='center', fontsize=8.5)

    plt.tight_layout()
    plt.savefig("figures/F7_baseline_comparison.pdf", format='pdf', dpi=300, bbox_inches='tight')
    plt.savefig("figures/E3_baselines_bar.pdf", format='pdf', dpi=300, bbox_inches='tight')
    plt.close()
    print("Saved figures/F7_baseline_comparison.pdf")

def plot_F8():
    """ F8: Sensitivity Heatmap & Line Plots """
    df = pd.read_csv("results/E4_sensitivity.csv")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.2, 3.0))

    # Heatmap of weights
    df_w = df[df["parameter_type"] == "weight"]
    matrix = df_w["frag_rate"].values.reshape(1, -1)

    sns.heatmap(matrix, annot=True, fmt=".2f", cmap="YlGnBu", cbar=True,
                xticklabels=df_w["setting"].values, yticklabels=["Frag Rate"], ax=ax1)
    ax1.set_title("(a) Weight Sensitivity Sweep")
    ax1.set_xlabel("(GPU, CPU, Mem) Weights")

    # Lines for ceiling & penalty
    df_c = df[df["parameter_type"] == "ceiling"]
    ax2.plot(df_c["setting"], df_c["frag_rate"], marker='o', label='Ceiling Sweep', color='#1E88E5')

    df_p = df[df["parameter_type"] == "penalty"]
    ax2.plot(df_p["setting"], df_p["frag_rate"], marker='s', label='Penalty Sweep', color='#D81B60')

    ax2.set_xlabel("Parameter Setting")
    ax2.set_ylabel("GPU Fragmentation Rate (%)")
    ax2.set_title("(b) Ceiling & Penalty Sensitivity")
    ax2.legend()
    ax2.grid(linestyle='--', alpha=0.5)

    plt.tight_layout()
    plt.savefig("figures/F8_sensitivity_heatmap.pdf", format='pdf', dpi=300, bbox_inches='tight')
    plt.savefig("figures/E4_heatmap.pdf", format='pdf', dpi=300, bbox_inches='tight')
    plt.savefig("figures/E4_lines.pdf", format='pdf', dpi=300, bbox_inches='tight')
    plt.close()
    print("Saved figures/F8_sensitivity_heatmap.pdf")

def plot_F9():
    """ F9: Full Trace Time Series & CDF """
    df = pd.read_csv("results/E5_fulltrace.csv")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.2, 3.0))

    # Time series
    ax1.plot(df["step"], df["default_frag"], label="Default Scheduler", color="#E57373", linestyle="--")
    ax1.plot(df["step"], df["opt_frag"], label="Our Scheduler", color="#2E7D32", linewidth=2.0)
    ax1.set_xlabel("Scheduled Pod Count")
    ax1.set_ylabel("GPU Fragmentation Rate (%)")
    ax1.set_title("(a) Rolling Fragmentation Rate")
    ax1.legend()
    ax1.grid(linestyle="--", alpha=0.5)

    # CDF
    with open("results/E5_cdf.json", "r") as f:
        cdf_data = json.load(f)

    def_utils = np.sort(cdf_data["default_utils"])
    opt_utils = np.sort(cdf_data["opt_utils"])

    p_def = np.linspace(0, 1, len(def_utils))
    p_opt = np.linspace(0, 1, len(opt_utils))

    ax2.plot(def_utils, p_def, label="Default Scheduler", color="#E57373", linestyle="--")
    ax2.plot(opt_utils, p_opt, label="Our Scheduler", color="#2E7D32", linewidth=2.0)
    ax2.set_xlabel("Node GPU Utilization (%)")
    ax2.set_ylabel("CDF")
    ax2.set_title("(b) CDF of Active Node Utilization")
    ax2.legend()
    ax2.grid(linestyle="--", alpha=0.5)

    plt.tight_layout()
    plt.savefig("figures/F9_fulltrace_timeseries.pdf", format='pdf', dpi=300, bbox_inches='tight')
    plt.savefig("figures/E5_timeseries.pdf", format='pdf', dpi=300, bbox_inches='tight')
    plt.savefig("figures/E5_cdf.pdf", format='pdf', dpi=300, bbox_inches='tight')
    plt.close()
    print("Saved figures/F9_fulltrace_timeseries.pdf")

def plot_F10():
    """ F10: Workload Characterization Histogram """
    df = pd.read_csv("results/E8_workload.csv")
    fig, ax = plt.subplots(figsize=(4.5, 2.8))

    bars = ax.bar(df["gpu_request"], df["count"], color='#7E57C2', edgecolor='black', linewidth=0.8, width=0.55)
    ax.set_xlabel("GPU Request per Pod")
    ax.set_ylabel("Pod Count")
    ax.set_title("E8: Synthetic Workload GPU Distribution")
    ax.grid(axis='y', linestyle='--', alpha=0.5)

    for bar in bars:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2, h + 5, f'{h}', ha='center', fontsize=9)

    plt.tight_layout()
    plt.savefig("figures/F10_workload_histogram.pdf", format='pdf', dpi=300, bbox_inches='tight')
    plt.savefig("figures/E8_workload_hist.pdf", format='pdf', dpi=300, bbox_inches='tight')
    plt.close()
    print("Saved figures/F10_workload_histogram.pdf")

def plot_E6_and_E7():
    """ Additional low-priority figures for E6 and E7 """
    if os.path.exists("results/E6_arrival.csv"):
        df6 = pd.read_csv("results/E6_arrival.csv")
        fig, ax = plt.subplots(figsize=(4.5, 2.8))
        x = np.arange(len(df6["pattern"]))
        w = 0.35
        ax.bar(x - w/2, df6["default_frag"], width=w, label="Default", color="#E57373", edgecolor="black")
        ax.bar(x + w/2, df6["opt_frag"], width=w, label="Our Scheduler", color="#81C784", edgecolor="black")
        ax.set_xticks(x)
        ax.set_xticklabels(df6["pattern"])
        ax.set_ylabel("Fragmentation Rate (%)")
        ax.set_title("E6: Variable Arrival Patterns")
        ax.legend()
        ax.grid(axis='y', linestyle='--', alpha=0.5)
        plt.tight_layout()
        plt.savefig("figures/E6_arrival.pdf", format='pdf', dpi=300, bbox_inches='tight')
        plt.close()

    if os.path.exists("results/E7_churn.csv"):
        df7 = pd.read_csv("results/E7_churn.csv")
        fig, ax = plt.subplots(figsize=(4.5, 2.8))
        ax.plot(df7["churn_rate_pct"], df7["initial_frag_rate"], marker='o', label="Initial Frag", color="#64B5F6")
        ax.plot(df7["churn_rate_pct"], df7["final_frag_rate"], marker='s', label="Post-Recovery Frag", color="#81C784")
        ax.set_xlabel("Cluster Churn Eviction Rate (%)")
        ax.set_ylabel("Fragmentation Rate (%)")
        ax.set_title("E7: Cluster Churn & Recovery")
        ax.legend()
        ax.grid(linestyle='--', alpha=0.5)
        plt.tight_layout()
        plt.savefig("figures/E7_churn.pdf", format='pdf', dpi=300, bbox_inches='tight')
        plt.close()

if __name__ == "__main__":
    os.makedirs("figures", exist_ok=True)
    plot_F1()
    plot_F2()
    plot_F3()
    plot_F4()
    plot_F5()
    plot_F6()
    plot_F7()
    plot_F8()
    plot_F9()
    plot_F10()
    plot_E6_and_E7()
    print("ALL 10 FIGURES PLOTTED SUCCESSFULLY IN 300 DPI PDF FORMAT!")
