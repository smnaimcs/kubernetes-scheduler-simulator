# Tier-matched bin-packing with look-ahead anti-fragmentation for GPU scheduling in heterogeneous Kubernetes clusters: a consolidation-first trade-off study

**Manuscript ID:** FGCS-D-26-03340 (major revision)  
**Authors:** Md. Shymon Islam, SM Naim, Md. Sakib Biswas, Shahoriar Shoaeb, Md. Nazmul Islam Mahin  
**Affiliation:** Department of Computer Science and Engineering, Shahjalal University of Science and Technology, Sylhet, Bangladesh

> *Changed because:* Title drops unqualified “mitigating GPU fragmentation” (E4: packing baselines win on frag; plan §0).

---

## Highlights

- On a five-seed synthetic benchmark, the plugin cuts the active-node footprint by **39.6%** versus naive bin-packing (**206.0±6.4** vs **340.8** nodes) at **2.92±0.50%** residual fragmentation, whereas pure packing policies achieve **0.55–1.72%** frag on ~338–374 nodes (E1, E4).
- On the full **8,152**-task Alibaba OpenB trace the plugin schedules **81.07%** of pods versus **88.22%** (default) and **85.11%** (FGD); ablations show this throughput loss is **intrinsic** to consolidation-first packing under heterogeneous CPU/memory/GPU demand (E2, E2b, D1/D2).
- After 10% pod eviction, peak fragmentation recovers within ~**16 ms** of replacement scheduling (E6). All latency figures are **simulation-only**; live-cluster validation remains future work (E10, E2c).

> *Changed because:* Highlights must carry both the consolidation win and the saturated-throughput / latency cost (R4, F1–F5).

---

## Abstract

We present a drop-in kube-scheduler score plugin for GPU scheduling in heterogeneous Kubernetes clusters that combines tier-matching, GPU-weighted bin-packing, a soft utilization ceiling, and a bounded look-ahead term. On a five-seed synthetic benchmark the plugin reduces the active-node footprint by 39.6% relative to a naive bin-packing baseline at 2.92±0.50% residual fragmentation, versus 0.55–1.72% for pure packing policies, and it recovers peak fragmentation within ~16 ms after 10% pod eviction. On the full 8,152-task Alibaba OpenB trace, however, the plugin schedules 81.07% of pods versus 88.22% for the default kube-scheduler and 85.11% for FGD, and per-pod scoring latency is 1.14–1.80× the default. Ablations show this throughput loss is intrinsic to consolidation-first bin-packing under heterogeneous CPU/memory/GPU demand: a GPU-only weight variant schedules 79.42% of pods, and tier-matching is a no-op on single-tier OpenB. The plugin is therefore best suited to clusters where active-node footprint, churn recovery, and burst headroom matter more than peak saturated throughput. All results are from a pure-Python simulation; live-cluster validation remains future work.

**Keywords:** GPU Scheduling; Kubernetes; Bin-Packing; Fragmentation; Heterogeneous Clusters; Consolidation Trade-off

> *Changed because:* Target abstract (plan); removes 63.2%, 8.6% latency win, 100% placement, production drop-in (R1–R4, R8).

---

## 1. Introduction

Deep learning has reshaped data-centre demand: inference, multi-GPU training, and large pre-training jobs share heterogeneous GPU fleets. Kubernetes is the dominant orchestrator, yet kube-scheduler still scores nodes largely as if GPUs were fungible integers—an assumption inherited from Borg-era homogeneous compute. The practical failure mode is **GPU fragmentation**: residual slots scattered across partially filled nodes that cannot admit the next multi-GPU request.

Prior work attacked this pathology from several angles. Fragmentation Gradient Descent (FGD) reduces unallocated GPUs under **fractional** GPU sharing; BFE jointly optimises completion time and fragmentation; migration systems such as Defrag remediate after the fact. What remains under-explored is a **synchronous, exclusive-allocation** score plugin that is drop-in compatible with kube-scheduler’s Score extension point and that states, honestly, what it optimises for.

This paper studies a consolidation-first plugin with four mechanisms—tier-matching (when pods carry a `gpu_spec`), GPU-weighted bin-packing, a soft utilisation ceiling, and look-ahead remainder scoring. The honest contribution is **not** “lowest fragmentation.” Against packing baselines the plugin leaves **higher** residual fragmentation; its distinctive win is a **substantially smaller active-node footprint**, plus controlled churn recovery and burst headroom. On saturated production-scale OpenB replay it schedules **fewer** pods than the default and than FGD/BFE, and that loss is intrinsic (D1/D2)—not a weight-tuning error.

**Trade-off (stated up front).** On unsaturated multi-tier synthetic workloads (five seeds), the plugin uses **206.0±6.4** active nodes at **2.92±0.50%** frag versus NaiveBP’s **0.55%** frag on **340.8** nodes (~**39.6%** fewer nodes, higher frag). On full OpenB (8,152 tasks) it schedules **81.07%** of pods versus **88.22%** default and **85.11%** FGD, at **1.14×** default per-pod simulation latency. Operators who need maximum saturated admission should prefer packing/spread policies; operators who need footprint, headroom, and churn behaviour should consider this plugin.

**Contributions.**

- **C1.** A drop-in kube-scheduler Score plugin combining tier-matching, GPU-weighted bin-packing, a soft utilisation ceiling, and look-ahead.
- **C2.** A systematic ablation (E3 + D1 + D2) isolating each mechanism, including the finding that zeroing CPU/memory weights **worsens** saturated throughput (D1: 79.42%).
- **C3.** A five-seed and 8,152-task OpenB evaluation (E1, E2) against six packing/spread baselines including FGD and BFE.
- **C4.** A quantified consolidation-versus-fragmentation trade-off (E3, E4) with saturated-throughput accounting (E2, E2b) and per-pod latency cost (E10, E2c).
- **C5.** Churn/failure/arrival and determinism studies (E6, E9).

> *Changed because:* Intro C1–C5 + trade-off paragraph (plan §1); removes old 63.2/28.4/8.6 claims (R4-C4, R4-C5).

---

## 2. Related Work

### 2.1 Fractional GPU sharing versus exclusive allocation

FGD defines a continuous fragmentation gradient over free-GPU vectors and targets **fractional / GPU-sharing** placements. Our setting is **exclusive integer GPUs**: a job receives whole GPUs or none. The design space, metrics, and failure modes differ: exclusive packing must reason about indivisible requests and multi-dimensional CPU/memory residuals, whereas sharing can pack sub-GPU slices. We therefore evaluate FGD and BFE as **packing baselines** in an exclusive harness (Python approximations), not as interchangeable solutions to the same problem.

> *Changed because:* R2-C1.

### 2.2 Fragmentation-aware and packing schedulers

Weng et al. (FGD) report large reductions in unallocated GPUs versus packing baselines under sharing. Deng et al. (BFE) combine completion-time and fragmentation objectives. Best-Fit, GPU-Packing, and Dot-Product remain standard exclusive packing references. We include NaiveBP, Best-Fit, GPU-Packing, Dot-Product, FGD, and BFE beside LeastAllocated so that consolidation claims are never reported against a spread-only foil alone.

### 2.3 Multi-tenant, middleware, and adaptive methods

ASTRAEA addresses long-term GPU-time fairness; our ceiling provides headroom, **not** QoS isolation. HAMi exposes bin-packing/spread policies for heterogeneous AI devices. AdaGap and OEF explore adaptive gap-aware and joint efficiency–fairness objectives; we cite them as complementary directions rather than direct competitors to a synchronous Score plugin.

### 2.4 Deterministic allocation in the IoT–Edge–Cloud continuum

Deterministic task offloading and resource allocation in the IoT–Edge–Cloud continuum share the need for predictable placement under tight latency and resource constraints. We briefly situate our deterministic score path in that broader agenda (citing the continuum offloading literature suggested in review), while keeping the empirical focus on Kubernetes GPU clusters.

> *Changed because:* R1 IoT-Edge papers; R4-C11 HAMi/AdaGap/OEF; FGD/BFE as baselines.

---

## 3. System Design

The plugin extends kube-scheduler’s Score path only (Filter unchanged). Figure 1 summarises the pipeline.

![Fig 1](figures/Fig1_architecture.png)

*Figure 1. Score-plugin pipeline. Tier-matching applies only when the pod carries a `gpu_spec` hint (D2: no-op on OpenB).*

### 3.1 Mechanisms (brief)

1. **Tier-matching.** Soft multiplier \(m_{\mathrm{tier}}\) aligned to GPU model ranks when `gpu_spec` is present.
2. **GPU-weighted bin-packing.** Composite fill score with default weights \((w_G,w_C,w_M)=(0.50,0.30,0.20)\).
3. **Soft utilisation ceiling.** If projected util on any dimension exceeds 85%, multiply score by 0.40.
4. **Look-ahead.** For requests \(\ge 4\) GPUs, adjust score by remainder alignment (exact fit / multiple-of-4 / otherwise).

### 3.2 Design rationale for the utilisation ceiling

Pure packing minimises residual fragmentation but packs nodes densely and expands the active set less aggressively under our multi-objective stack. E3 (seed 42) shows bin-packing alone at **1.57%** frag / **341** nodes versus the full stack at **3.61%** frag / **208** nodes. E5 shows the penalty knob: 0.30→0.50 moves frag from **5.66%→0.81%**. The ceiling is exactly the mechanism that **loses raw frag to packing** while **winning consolidation and burst headroom**.

> *Changed because:* Plan Design; E3/E5; R2-C4.

### 3.3 CPU-only overflow policy

CPU-only pods receive a 1.5× soft bonus on zero-GPU nodes (implied relative score **0.667** on GPU nodes). This is **soft fallback**, not quarantine. Under a 600-pod CPU surge against 310 CPU-only nodes, **112 (18.7%)** CPU pods land on GPU nodes; all pods still schedule (E8).

> *Changed because:* R1-C4 / E8.

### 3.4 Tier-matching is workload-dependent

Tier-matching is active only when pods carry `gpu_spec`. On OpenB, `gpu_spec` is mostly empty: disabling tier (D2) yields **identical** schedule counts, rejection tallies, fragmentation, stranded GPUs, and util to the full stack (**81.07%** scheduled). Tier is therefore **not** listed as a top-line contribution; it matters on multi-tier synthetic suites where specs are populated (E3 BP+Tier reduces nodes 341→307).

> *Changed because:* R7, D2, F4.

---

## 4. Experimental Setup

**Cluster.** 1,213 GPU nodes from Alibaba OpenB node inventory (6,212 GPUs total).

**Workloads.** (i) Synthetic 500-pod multi-tier mix, seeds \(\{42,7,123,2024,999\}\). (ii) Full OpenB default pod trace, **8,152** tasks. GPU-request distributions (E7):

**Table 2. Workload GPU-request distribution (E7).**

| GPU req | Synthetic 500 | OpenB 8152 |
|---------|---------------|------------|
| 0 | 45 (9.0%) | 1088 (13.4%) |
| 1 | 157 (31.4%) | 6989 (85.7%) |
| 2 | 111 (22.2%) | 16 (0.2%) |
| 4 | 126 (25.2%) | 15 (0.2%) |
| 8 | 61 (12.2%) | 44 (0.5%) |

**Baselines (Table 1).** Default (LeastAllocated), Best-Fit, GPU-Packing, Dot-Product, FGD, BFE, NaiveBP, proposed full stack, and ablations (BP, BP+LA, BP+Tier; D1 GPU-only weights; D2 no-tier).

**Fragmentation metrics.** Primary ratio \(\mathrm{frag}=100\cdot(\sum \mathrm{free\ on\ partial\ nodes})/(\sum \mathrm{free\ GPUs})\). At saturation, when empty-node free GPUs hit zero, the ratio reaches **100% by construction** for consolidating packers (Fix A). We therefore also report **absolute stranded free GPUs** and stranded/capacity. Exclusive OpenB \(\sum\)`num_gpu` demand (7,433) exceeds capacity (6,212); fractional `gpu_milli` is not modelled.

**Harness.** Pure-Python score simulator mirroring the plugin; FGD/BFE are packing approximations. All latencies are **simulation-only**.

> *Changed because:* Plan §4; E7; Fix A; R5 seeds; R2 packing baselines.

---

## 5. Evaluation

### 5.1 Multi-seed stability (E1)

![Fig 3](figures/Fig3_multiseed_E1.png)

*Figure 3. Multi-seed boxplots (E1).*

**Table 3. Five-seed means (E1).**

| Policy | Frag % | Active nodes | GPU util % |
|--------|--------|--------------|------------|
| Default | 43.49±0.82 | 454.8±6.0 | 17.6±0.8 |
| Proposed | 2.92±0.50 | 206.0±6.4 | 19.9±0.5 |

Proposed is far below default on frag **and** nodes, but E4 shows packing baselines still undercut proposed on frag.

> *Changed because:* F1; R5.

### 5.2 Packing-baseline comparison (E4) — primary

![Fig 4](figures/Fig4_baselines_E4.png)

*Figure 4. E4 five-seed means: frag and active nodes.*

**Table 4. Packing baselines (E4, 5-seed means).**

| Baseline | Frag mean % | Active nodes |
|----------|-------------|--------------|
| NaiveBP | **0.55** | 340.8 |
| GPU-Packing / FGD | **0.57** | 337.6 |
| BFE | 0.86 | 374.2 |
| BestFit | **1.72** | 340.4 |
| **Proposed** | **2.92** | **206.0** |
| DotProduct | 16.8 | 314.2 |
| Default | 43.5 | 454.8 |

**Packing baselines win on fragmentation; the proposed plugin wins on consolidation** (~**39.6%** fewer active nodes than NaiveBP: \((340.8-206.0)/340.8\)).

> *Changed because:* F2; R2; R3 (worse-on-frag stated in same breath).

### 5.3 Ablation (E3 + D2)

**Table 5. Ablation (E3 seed 42) and OpenB D2.**

| Variant | Frag % | Active nodes | Notes |
|---------|--------|--------------|-------|
| NaiveBP | 0.54 | 344 | Lowest frag |
| BP alone | 1.57 | 341 | |
| BP + look-ahead | 1.57 | 341 | |
| BP + tier | 1.61 | 307 | Tier helps nodes on synthetic |
| **Full stack** | **3.61** | **208** | Best consolidation |
| **D2 no-tier (OpenB)** | 88.51 ratio / 339 stranded | — | **Identical** to full stack on OpenB (81.07% sched) |

> *Changed because:* R4-C2; D2 row required.

### 5.4 Consolidation versus fragmentation trade-off (E3)

![Fig 2](figures/Fig2_consolidation_vs_frag_E3.png)

*Figure 2. Headline trade-off: full stack sits at higher frag, far fewer nodes (E3).*

The ceiling and multi-resource terms buy footprint and headroom at the cost of residual frag relative to NaiveBP/BP. This is the paper’s central empirical claim.

> *Changed because:* Plan §5.4; must appear in abstract/intro/here/conclusion.

### 5.5 OpenB trace replay (E2 + Fix A)

![Fig 5](figures/Fig5_openb_E2.png)

*Figure 5. OpenB results emphasising stranded GPUs and throughput (not the degenerate ratio alone).*

**Table 6. OpenB 8,152-task replay (E2).**

| Scheduler | Frag ratio % | Stranded free GPUs | Stranded/cap % | Empty-node free | Util % | Pods sched % |
|-----------|--------------|--------------------|----------------|-----------------|--------|--------------|
| Proposed | 88.51 | **339** | 5.46 | 44 | 93.83 | **81.07** |
| FGD | 100.0† | **35** | 0.56 | 0 | 99.44 | 85.11 |
| BFE | 100.0† | **48** | 0.77 | 0 | 99.23 | 84.95 |
| Default | 31.37 | 16 | 0.26 | 35 | 99.18 | **88.22** |

† Saturation-degenerate (`empty_node_free=0`). FGD/BFE look “worst” on the ratio while leaving the **fewest** stranded GPUs; proposed schedules **fewer** pods than default, FGD, and BFE.

> *Changed because:* F3; Fix A; R6.

### 5.6 Throughput and latency under saturation (E2b + D1 + D3)

![Fig 6](figures/Fig6_throughput_E2b_D1.png)

*Figure 6. Saturated throughput: proposed vs D1/D2 and baselines.*

**Table 7. Throughput and rejections (E2b + D1/D2).**

| Scheduler | Sched % | Rejected | Primary reason |
|-----------|---------|----------|----------------|
| Proposed | 81.07 | 1543 | gpu_cpu_mem_joint |
| D1 GPU-only weights | **79.42** | 1678 | gpu_cpu_mem_joint |
| D2 no-tier | 81.07 | 1543 | gpu_cpu_mem_joint (identical) |
| FGD | 85.11 | 1214 | gpu_cpu_mem_joint |
| BFE | 84.95 | 1227 | gpu_cpu_mem_joint |
| Default | **88.22** | 960 | gpu_cpu_joint |

Ceiling hard-rejects = 0 (soft score only). The **81.07% vs 88.22%** gap is a first-class result, not a footnote.

### 5.7 Why GPU-only weighting reduces throughput (D1)

Zeroing CPU/memory weights makes packing greedier on GPU fill, consuming joint CPU/memory headroom that later pods need. Throughput falls from 81.07% to **79.42%**—evidence that the multi-resource term is load-bearing under heterogeneous demand, and that the OpenB loss is **not** fixed by “just pack GPUs harder.”

> *Changed because:* F4 mechanistic insight.

### 5.8 Parameter sensitivity (E5)

![Fig 7](figures/Fig7_sensitivity_E5.png)

*Figure 7. Weight sweep (E5).*

Weight-grid frag stays in **2.95–3.88%**. Ceiling 80/85/90% → 3.33/3.61/2.64%. Penalty 0.30/0.40/0.50 → **5.66/3.61/0.81%**. Defaults are empirical OpenB-calibrated operating points inside a stable band.

### 5.9 Churn, failures, arrival patterns (E6)

![Fig 8](figures/Fig8_churn_E6.png)

*Figure 8. Churn recovery (E6).*

Peak frag after failure stays **4.37–6.26%**. Restore ~**1.5 / 16 / 73 ms** at 5/10/20% eviction. Look-ahead threshold 2 vs 4: thresh=2 lowers initial frag (2.64 vs 3.61) but raises hotspots (122 vs 106). Network instability is **not** modelled.

### 5.10 CPU-only fallback (E8)

Soft fallback confirmed: 18.7% of CPU pods on GPU nodes under surge; relative GPU-node score factor 0.667; 100% scheduled in that stress test.

### 5.11 Determinism (E9)

Bit-identical repeats; ascending vs descending node-list order yields identical placements (stable `node.sn` tie-break). Production lexicographic name-order hotspots remain a risk to acknowledge even though simulation shows no ordering skew.

### 5.12 Per-pod scheduling latency (E10, E2c) — simulation-only

**Table 8. Per-pod latency normalised (E2c/D3; simulation-only).**

| Suite | Scheduler | Per scheduled (ms) | vs default |
|-------|-----------|--------------------|------------|
| OpenB | Proposed | **0.866** | **1.14×** |
| OpenB | Default | 0.759 | 1.00× |
| OpenB | FGD | 0.584 | 0.77× |
| OpenB | BFE | 0.545 | 0.72× |
| Synth seed42 | Proposed | **1.503** | **1.80×** |
| Synth seed42 | Default | 0.835 | 1.00× |
| Synth seed42 | FGD | 0.881 | 1.06× |
| Synth seed42 | BestFit | 0.823 | 0.99× |

The scoring-cost gap **survives** throughput normalisation. We never claim “lower latency.”

> *Changed because:* F5; R4; R8.

---

## 6. Discussion and Limitations

- Pure-Python simulation; **no live-cluster** validation.
- Node consolidation **≠ power savings** without drain/power-down orchestration.
- No multi-tenant fairness guarantee; ceiling is headroom, not QoS isolation.
- **No network-instability** model.
- Lexicographic tie-break could hotspot hardware in production (E9: no sim skew).
- Look-ahead \(\ge 4\) GPU threshold is heuristic (E6: 2 vs 4 trade-off).
- FGD/BFE in-harness are **Python packing approximations**, not Go plugin binaries.
- **Intrinsic saturated-throughput loss** on OpenB: **81.07%** vs **88.22%** pods scheduled; D1 worsens to 79.42%; D2 unchanged—consolidation-first under heterogeneous demand.
- **Per-pod scoring latency 1.14–1.80×** default; simulation-only.
- **Tier-matching is workload-dependent**; no-op on single-tier OpenB (D2).
- Frag **ratio degenerates** at saturation; prefer absolute stranded-GPU metrics (Fix A). Exclusive OpenB demand exceeds capacity; `gpu_milli` sharing is not modelled.

> *Changed because:* Plan §6; all eleven+ bullets.

---

## 7. Conclusion

We reframed GPU-aware kube-scheduler scoring as a **consolidation-first trade-off**, not a fragmentation-minimising oracle. On five-seed synthetic workloads the plugin delivers ~**39.6%** fewer active nodes than NaiveBP at **2.92±0.50%** residual frag (worse than packing’s **0.55–1.72%**). On saturated OpenB it schedules **81.07%** of pods versus **88.22%** default and **85.11%** FGD, with **1.14–1.80×** per-pod simulation latency; D1/D2 show that loss is intrinsic. The plugin fits clusters that value footprint, churn recovery, and burst headroom over peak saturated admission. Future work: live-cluster validation, fairness integration, power-down orchestration, and network-failure replay.

> *Changed because:* Honest conclusion; no 63.2%/production/latency-win.

---

## Data availability

Experiment scripts, processed CSVs (E1–E10, E2b, E2c), plots, and diagnosis logs are in `fgcs_reviewer_experiments/`. Numbers in this manuscript trace to `results/processed/*.csv`.

---

## References (additions / emphasis for revision)

[Existing FGD, BFE, El Kafhali, Beltre, ASTRAEA, … retained.]  
**Added / deepened:** HAMi (CNCF sandbox); AdaGap; OEF; deterministic IoT–Edge–Cloud offloading works cited per Reviewer #1; explicit exclusive-vs-fractional positioning of FGD.

*(Full Vancouver/BibTeX list to be merged from the original manuscript bibliography during camera-ready typesetting.)*
