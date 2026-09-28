# Experimental Revision Package
**Paper:** "Mitigating GPU fragmentation in heterogeneous Kubernetes clusters via tier-matched bin-packing with look-ahead anti-fragmentation"  
**Target Venue:** Future Generation Computer Systems (Elsevier)

This package contains the complete experimental artifact, scripts, results, publication figures, and LaTeX tables for the major revision of FGCS-D-26-03340.

---

## 📁 Repository Structure
```
revision/
├── README.md                 # Execution and reproduction guide
├── requirements.txt          # Python dependencies
├── configs/                  # Cluster and scheduler YAML configs
├── workloads/                # Generated synthetic & Alibaba workload CSVs
├── results/                  # Raw experimental results (CSVs and JSONs)
├── figures/                  # 10 publication figures (300 DPI PDFs)
├── tables/                   # 11 LaTeX tables (booktabs format)
├── scripts/
│   ├── workload_generator.py # Workload synthesis and Alibaba trace parsing
│   ├── run_experiment.py     # Master runner for experiments E1-E8
│   ├── plot_results.py       # Matplotlib figure generation (F1-F10)
│   ├── generate_tables.py    # LaTeX table generation (T1-T11)
│   └── run_all.sh            # One-click execution script
└── analysis/
    ├── findings.md           # Experiment-by-experiment analysis & paper diffs
    └── FINAL_REPORT.md       # Final revision report and response synthesis
```

---

## 🚀 Quickstart Reproduction Command
To reproduce all experiments, figures, and tables from scratch:
```bash
bash experiments/run_all.sh
```

---

## 📊 Summary of Experiments
- **E1: Multi-Seed Evaluation** (Seeds 42, 123, 456, 789, 1011) --- Evaluates fragmentation, active nodes, latency, and paired t-test $p$-values.
- **E2: Ablation Study** (V0--V4) --- Measures % contribution of bin-packing, tier matching, and look-ahead anti-fragmentation.
- **E3: Packing Baselines** --- Benchmarks against Best-Fit, GPU-Packing, Dot-Product, and Default.
- **E4: Sensitivity Analysis** --- Sweeps weights, utilization ceiling, penalty multiplier, and look-ahead threshold.
- **E5: Full Trace Replay** --- Replays 2,000 tasks from the Alibaba OpenB production trace.
- **E6: Variable Arrival** --- Tests Poisson, bursty, and uniform arrival patterns.
- **E7: Cluster Churn** --- Evicts 5%, 10%, 20% of pods randomly to measure recovery time.
- **E8: Workload Characterization** --- Quantifies pod distribution across 1, 2, 4, 8 GPU and CPU-only requests.
