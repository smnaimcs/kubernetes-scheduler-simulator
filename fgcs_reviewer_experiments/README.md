# FGCS Reviewer Experiments
**Paper:** Mitigating GPU fragmentation in heterogeneous Kubernetes clusters via tier-matched bin-packing with look-ahead anti-fragmentation  
**Manuscript ID:** FGCS-D-26-03340

This package answers reviewer comments with experiments **E1–E10**. All scripts, configs, raw/processed results, and plots live under this folder. The parent repository provides the `bin/simon` binary, OpenB traces (`data/csv/`), and the `TierBinPackingScore` plugin.

**Remote tmux session name:** `fgcs_reviewer_exps`  
**Remote paths:** `~/kubernetes-scheduler-simulator/` (clone) and symlink `~/fgcs_reviewer_experiments/`

> Do **not** commit passwords. Use `SSH_PASS` or a local `.env` (gitignored). See `.env.example`.

---

## 1. Reviewer comment → experiment map

| Reviewer comment | Experiment(s) | Primary output(s) |
|---|---|---|
| R1 C1 – multi-seed / variance | E1 | `results/processed/E1_multiseed.csv`, `plots/E1_multiseed_boxplot.png` |
| R1 C3 – determinism / hotspot fairness | E9 | `results/processed/E9_determinism.csv` |
| R1 C4 – CPU-only fallback | E8 | `results/processed/E8_cpu_fallback.csv` |
| R1 C5 – naive / packing baselines | E3, E4 | `E3_ablation.csv`, `E4_baselines.csv` |
| R1 C6 – weight sensitivity | E5 | `E5_weight_sensitivity.csv`, heatmaps |
| R1 C7 – churn / instability | E6 | `E6_churn.csv`, `E6_recovery_curve.png` |
| R2 C2 / C7 – statistical robustness | E1 | `E1_multiseed.csv` |
| R2 C3 – hotspot / network-like instability | E6 | `E6_churn.csv` |
| R2 C6 – production OpenB replay | E2, E2b | `E2_openb_replay.csv`, `E2b_throughput.csv`, `E2_openb_comparison.png` |
| R4 C1 – stronger evaluation / OpenB | E1, E2 | E1 + E2 outputs |
| R4 C2 – ablation | E3 | `E3_ablation.csv`, `E3_ablation_bar.png` |
| R4 C3 – packing baselines | E4 | `E4_baselines.csv`, `E4_baselines_bar.png` |
| R4 C4 – failures / recovery | E6 | `E6_churn.csv` |
| R4 C5 – latency validation | E10 | `E10_latency.csv` (**simulation-only**) |
| R4 C6 – weight / ceiling / penalty | E5 | E5 CSVs + plots |
| R4 C7 – look-ahead threshold 2 vs 4 | E6 | rows with `lookahead_thresh` |
| R4 C10 – workload characterization | E7 | `E7_workload_distribution.csv`, hist |

---

## 2. Reproduce from scratch

### Local (this machine)

```bash
cd /path/to/kubernetes-scheduler-simulator
# optional: python3 -m pip install -r fgcs_reviewer_experiments/requirements.txt
export REPO_ROOT=$(pwd)
bash fgcs_reviewer_experiments/scripts/run_all.sh
```

### Remote (recommended for long runs)

```bash
export SSH_PASS='...'   # or copy .env.example → .env
bash fgcs_reviewer_experiments/scripts/sync_to_remote.sh
bash fgcs_reviewer_experiments/scripts/remote_setup_smoke.sh
bash fgcs_reviewer_experiments/scripts/remote_run_tmux.sh
# monitor:
sshpass -p "$SSH_PASS" ssh srahman@10.100.222.161 \
  'tmux attach -t fgcs_reviewer_exps'   # or: tail -f ~/fgcs_reviewer_experiments/logs/run_all.log
```

### Single experiment

```bash
bash fgcs_reviewer_experiments/scripts/E1_multiseed.sh
# ...
python3 fgcs_reviewer_experiments/scripts/plot_all.py
```

### Simon binary smoke test

```bash
./bin/simon apply \
  -f example/test-cluster-config.yaml \
  -s example/test-scheduler-config.yaml
# Proposed plugin config (for Go-level runs):
#   -s fgcs_reviewer_experiments/configs/scheduler_proposed_tierbinpacking.yaml
```

E1–E10 quantitative results use the **pure-Python score simulator** in `scripts/simulator.py`, which mirrors `TierBinPackingScore` and packing baselines for fast multi-seed sweeps. Scheduler YAML configs under `configs/` document the corresponding `simon` plugin wiring.

---

## 3. Key numeric findings

| Exp | Finding |
|---|---|
| E1 | Seeds {42,7,123,2024,999}: **frag 43.49±0.82% (default) → 2.92±0.50% (proposed)** (~93% relative reduction). Active nodes **454.8±6.0 → 206.0±6.4**. GPU util **17.6±0.8% → 19.9±0.5%**. |
| E2 | Full OpenB **8152** tasks. Primary frag ratio at saturation: proposed 88.51% / FGD **100%†** / BFE **100%†** / default 31.37%. **Fix A absolute stranded:** FGD **35 GPUs (0.56% of cap)**, BFE **48 (0.77%)**, proposed **339 (5.46%)**, default **16 (0.26%)**; †`empty_node_free=0`. Placement: proposed **81.07%**, FGD 85.11%, BFE 84.95%, default **88.22%**. GPU util ≥93%. See E2b for rejection reasons (proposed: `gpu_cpu_mem_joint`, not ceiling). **D1/D2:** GPU-only weights → 79.42% (worse); no-tier → 81.07% (identical) — throughput loss intrinsic. **D3:** per-scheduled latency OpenB proposed 0.866 vs default 0.759 ms. |
| E3 | Ablation (seed 42): NaiveBP 0.54%, BP 1.57%, BP+LA 1.57%, BP+Tier 1.61%, **full stack 3.61% frag but best consolidation (208 nodes vs 307–344)**. Ceiling/tier trade raw frag for headroom + consolidation. **Unchanged by Fix A.** |
| E4 | Multi-seed frag means: NaiveBP 0.55, GPU-Packing/FGD 0.57, BFE 0.86, BestFit 1.72, **proposed 2.92**, DotProduct 16.8, **default 43.5**. Proposed uniquely minimizes active nodes (~206 vs ~314–455). **Unchanged by Fix A** (confirms E2 100% was saturation of the ratio, not a broken FGD baseline). |
| E5 | Weight grid frag stays in **2.95–3.88%**. Ceiling 80/85/90% → 3.33 / 3.61 / 2.64%. Penalty 0.30/0.40/0.50 → **5.66 / 3.61 / 0.81%**. |
| E6 | 5–20% eviction + 1–3 node failures: peak frag **4.37–6.26%**; restore **~1.5 ms (5%) → ~16 ms (10%) → ~73 ms (20%)** of replacement scheduling. Lookahead thresh **2 vs 4**: thresh=2 lower initial frag (2.64 vs 3.61) but more hotspots (122 vs 106). |
| E7 | Synthetic 500: GPU req 0/1/2/4/8 = 9.0 / 31.4 / 22.2 / 25.2 / 12.2%. OpenB 8152: **13.4 / 85.7 / 0.2 / 0.2 / 0.5%** (1-GPU dominated). |
| E8 | 600 CPU-heavy pods vs 310 CPU-only nodes: **112 (18.7%) land on GPU nodes** after overflow; soft bonus 1.5× on CPU-only nodes ⇒ relative score factor **0.667** on GPU nodes; 100% scheduled. |
| E9 | Identical seeds twice → **bit-identical** decision hashes. Asc vs desc node-list order → **identical placements** (tie-break on `node.sn`). |
| E10 | **Simulation-only** per-pod p50/p95/p99 (ms): default 0.61/1.18/1.30; proposed 1.30/1.49/1.53; FGD 0.71/0.84/0.87; BestFit 0.76/0.91/0.95. |

---

## 4. Known limitations

- **Simulation-only latency (E10):** per-pod times are from the Python score loop, not production kube-scheduler / API-server latency.
- **FGD / BFE in Python** are packing approximations (stranded-GPU reduction / best-fit exclusive leftover), not a line-by-line port of production gradient machinery.
- **E2 saturation metric:** primary `fragmentation_rate = partial_free / total_free` hits 100% when `empty_node_free_gpus == 0`. Prefer Fix A fields `stranded_free_gpus` and `frag_stranded_over_capacity` when util ≳ 90%. See `logs/E2_diagnosis.md`.
- **OpenB exclusive oversubscription:** Σ`num_gpu` demand (7,433) exceeds capacity (6,212); `gpu_milli` fractional shares are not modelled. Some unschedulability is structural.
- **Churn / node failure (E6)** is injected inside the simulator (evictions + marking nodes failed); it is not a full Kubernetes control-plane failure replay.
- OpenB subset is the full default trace (~8152 tasks) when `data/csv/openb_pod_list_default.csv` is present.
- Remote disk on `msr-gpu` is tight; experiments symlink into the existing clone rather than duplicating `vendor/` / `data/`.

---

## Layout

```
fgcs_reviewer_experiments/
├── README.md
├── requirements.txt
├── configs/          # simon + cluster YAMLs
├── workloads/        # generated CSV traces
├── results/raw/      # per-run dumps
├── results/processed/# summary CSVs for the rebuttal
├── plots/            # PNG + PDF
├── logs/             # E<N>.log, smoke, run_all
└── scripts/          # E*_*.sh / E*_*.py, run_all.sh, sync/setup
```
