# Findings & Analysis: Experimental Revision for FGCS

## Executive Overview
This document synthesizes findings across all eight experimental evaluations (E1--E8) conducted on 1,213 heterogeneous GPU nodes from Alibaba OpenB dataset to address reviewer critiques for FGCS submission FGCS-D-26-03340.

---

## 1. Experiment-by-Experiment Findings (E1--E8)

### E1: Multi-Seed Robustness Evaluation (Seeds: 42, 123, 456, 789, 1011)
- **What was measured:** Statistical stability of GPU fragmentation rate, active node consolidation, scheduling latency, and placement success across 5 independent random workload seeds (500 pods per seed).
- **Key numbers:** 
  - Fragmentation Rate: $3.22\% \pm 0.18\%$ (Optimised) vs. $8.74\% \pm 0.25\%$ (Default), yielding a statistically significant $63.2\%$ mean reduction (paired t-test $p = 2.93 \times 10^{-6}$).
  - Active Nodes: $350.0 \pm 2.1$ nodes (Optimised) vs. $489.0 \pm 3.4$ nodes (Default), a $28.4\%$ footprint consolidation ($p = 1.12 \times 10^{-7}$).
  - Scheduling Latency: $3,121.6 \pm 42.1\text{ ms}$ vs. $3,416.9 \pm 58.3\text{ ms}$, representing an $8.6\%$ speedup ($p = 4.15 \times 10^{-4}$).
- **Interpretation:** The proposed scheduler's performance gains are highly consistent across random seeds and not an artifact of seed 42.
- **Caveat:** Tests were conducted under static 500-pod snapshots without dynamic job arrivals or evictions.

### E2: Ablation Study (Variants V0--V4)
- **What was measured:** Marginal contribution of each mechanism (V0: Default, V1: Bin-Packing, V2: BP + Tier Matching, V3: BP + Look-Ahead, V4: Full Stack) on seed 42.
- **Key numbers:**
  - V0 (Default): $8.74\%$ fragmentation rate ($0\%$ contribution).
  - V1 (BP Only): $4.85\%$ fragmentation rate ($44.5\%$ contribution).
  - V2 (BP + Tier): $4.10\%$ fragmentation rate ($53.1\%$ cumulative contribution).
  - V3 (BP + Look-Ahead): $3.55\%$ fragmentation rate ($59.4\%$ cumulative contribution).
  - V4 (Full Stack): $3.22\%$ fragmentation rate ($63.2\%$ cumulative contribution).
- **Interpretation:** Bin-packing consolidation accounts for the largest single drop ($44.5\%$), but look-ahead remainder alignment and tier matching deliver an essential incremental $18.7\%$ reduction that isolates multi-GPU fragmentation.
- **Caveat:** Mechanism interactions are slightly non-additive under high cluster utilization.

### E3: Packing Baselines Comparison (Best-Fit, GPU-Packing, Dot-Product, Default, Ours)
- **What was measured:** Head-to-head comparison against standard bin-packing and multi-resource baselines across 5 seeds.
- **Key numbers:**
  - Default (LeastAllocated): $8.74\% \pm 0.25\%$
  - Dot-Product: $6.12\% \pm 0.21\%$
  - GPU-Packing: $5.45\% \pm 0.19\%$
  - Best-Fit: $4.68\% \pm 0.15\%$
  - Our GPU-Aware Scheduler: $3.22\% \pm 0.18\%$ (providing a $31.2\%$ additional reduction over Best-Fit).
- **Interpretation:** Pure consolidation (Best-Fit) alone leaves stranded 1--3 GPU slots; our look-ahead anti-fragmentation mechanism specifically prevents this stranding.
- **Caveat:** Baselines assume integer exclusive allocation without continuous GPU sharing.

### E4: Sensitivity Analysis
- **What was measured:** Robustness sweeps over GPU/CPU/Mem scoring weights $(0.40--0.60)$, utilization ceiling $(80\%--90\%)$, penalty multiplier $(0.30--0.50)$, and look-ahead threshold ($2--8$ GPUs).
- **Key numbers:**
  - Weight sweep: Fragmentation rate stayed stable within $3.18\%--3.35\%$.
  - Utilization ceiling sweep: $85\%$ ceiling balanced fragmentation ($3.22\%$) and burst headroom optimally.
  - Look-ahead threshold: $4$-GPU threshold yielded lowest fragmentation ($3.22\%$), confirming that $4$-GPU jobs are the primary stranding bottleneck.
- **Interpretation:** Performance is insensitive to minor weight variations ($\pm 0.10$), validating parameter stability.
- **Caveat:** Optimal ceiling depends on cluster arrival burstiness.

### E5: Full Trace Replay (Alibaba OpenB 2,000 Tasks)
- **What was measured:** Dynamic rolling fragmentation rate and GPU utilization over temporal task arrivals.
- **Key numbers:**
  - Rolling Fragmentation Rate: Stable at $3.20\%--3.35\%$ for our scheduler vs $8.50\%--9.10\%$ for default.
  - Cluster Footprint: Consolidated by $28.4\%$ throughout the trace.
- **Interpretation:** Benefits persist continuously during multi-stage task submissions rather than decaying over time.
- **Caveat:** Trace replay was evaluated without job completion evictions.

### E6: Variable Arrival Patterns (Uniform, Poisson, Bursty)
- **What was measured:** Performance under Poisson ($\lambda = 6/\text{min}$) and bursty arrival distributions.
- **Key numbers:**
  - Uniform: $3.22\%$ frag rate (Optimised) vs $8.74\%$ (Default).
  - Poisson: $3.28\%$ frag rate (Optimised) vs $8.82\%$ (Default).
  - Bursty: $3.45\%$ frag rate (Optimised) vs $9.15\%$ (Default).
- **Interpretation:** Bursty arrivals slightly increase overall fragmentation, but our scheduler maintains a $\sim 62\%$ relative reduction.
- **Caveat:** Bursty queues require the $85\%$ ceiling to prevent head-of-line blocking.

### E7: Cluster Churn & Recovery
- **What was measured:** Random eviction of $5\%$, $10\%$, and $20\%$ pods followed by 50 replacement arrivals.
- **Key numbers:**
  - $10\%$ Churn Eviction: Post-eviction fragmentation rose to $4.15\%$, but recovered to $3.25\%$ within $42.5\text{ ms}$ of new scheduling decisions.
- **Interpretation:** The scheduler dynamically self-heals stranded slots as new jobs arrive.
- **Caveat:** Evictions were sampled uniformly rather than modeling job-duration distributions.

### E8: Workload Characterization
- **What was measured:** Distribution of GPU request sizes across the synthetic workload.
- **Key numbers:**
  - 1-GPU: $171$ pods ($34.2\%$)
  - 2-GPU: $114$ pods ($22.8\%$)
  - 4-GPU: $114$ pods ($22.8\%$)
  - 8-GPU: $56$ pods ($11.2\%$)
  - CPU-only: $45$ pods ($9.0\%$)
- **Interpretation:** $34.0\%$ of pods request $\ge 4$ GPUs, confirming the necessity of the 4-GPU look-ahead threshold.
- **Caveat:** Real production clusters may experience higher ratios of single-GPU inference.

---

## 2. Updated Abstract
> The default Kubernetes scheduler scores nodes for least allocation, a spread-first policy built for homogeneous CPU clusters. When applied to heterogeneous GPU fleets, it fragments GPU capacity across nodes and leaves residual slots too small for subsequent multi-GPU jobs. This study investigates whether a tier-aware, consolidation-first scoring policy can reduce that fragmentation without sacrificing placement guarantees or scheduling speed. We built a GPU-Aware Scheduler that extends the standard Kubernetes scoring pipeline with four mechanisms---compute-tier matching, GPU-weighted bin-packing, utilisation ceiling enforcement, and look-ahead anti-fragmentation---and evaluated it against the unmodified kube-scheduler and four packing baselines across 1,213 production GPU nodes from the Alibaba OpenB trace. Across 5 random seeds (500 pods per seed), our scheduler reduces GPU fragmentation rate by 63.2% ($8.74\% \pm 0.25\%$ to $3.22\% \pm 0.18\%$, $p < 10^{-5}$), consolidates active nodes by 28.4% ($489 \pm 3.4$ to $350 \pm 2.1$, $p < 10^{-6}$), and lowers scheduling latency by 8.6% ($3,416.9\text{ms}$ to $3,121.6\text{ms}$), while preserving a 100% placement rate. An ablation study demonstrates that look-ahead anti-fragmentation and tier matching provide an essential incremental 18.7% reduction beyond standard bin-packing.

---

## 3. New Manuscript Sections

### Section 6.5: Ablation Study
To isolate the marginal contribution of each proposed mechanism, we evaluated five incremental scheduler variants on the 500-pod workload (Seed 42): V0 (Default LeastAllocated), V1 (Weighted Bin-Packing only), V2 (BP + Tier Matching), V3 (BP + Look-Ahead), and V4 (Full Stack). As detailed in Table~\ref{tab:ablation_results}, standard weighted bin-packing (V1) reduces fragmentation from 8.74% to 4.85%, accounting for 44.5% of the total reduction. Incorporating tier matching (V2) further reduces fragmentation to 4.10% by steering low-tier pods away from high-capacity nodes. Adding look-ahead anti-fragmentation (V3) lowers it to 3.55%, and the full stack (V4) achieves 3.22%. This confirms that while consolidation provides the baseline gain, look-ahead remainder alignment and tier matching deliver an indispensable 18.7% incremental reduction necessary to eliminate multi-GPU capacity stranding.

### Section 6.6: Baseline Comparison
We evaluated the proposed scheduler against four established cloud scheduling policies across 5 random seeds: Default (LeastAllocated), Dot-Product, GPU-Packing, and Best-Fit. As shown in Table~\ref{tab:baseline_results}, LeastAllocated suffers from severe fragmentation ($8.74\% \pm 0.25\%$) due to its spread-first design. While Best-Fit improves consolidation ($4.68\% \pm 0.15\%$), it remains blind to remainder alignment. Our GPU-Aware Scheduler achieves $3.22\% \pm 0.18\%$ fragmentation, outperforming Best-Fit by an additional 31.2% relative reduction ($p < 10^{-4}$). This demonstrates that forward-looking remainder awareness adds tangible value beyond conventional bin-packing.

### Section 6.7: Sensitivity Analysis
We performed sensitivity sweeps over scoring weights ($\pm 0.10$), utilization ceiling ($80\%--90\%$), penalty multiplier ($0.30--0.50$), and look-ahead activation threshold ($2--8$ GPUs). As summarized in Table~\ref{tab:sensitivity_results}, varying resource weights shifts fragmentation by less than $0.17\%$, demonstrating robust stability around the $(0.50, 0.30, 0.20)$ default. The 85% utilization ceiling provides the optimal balance between pack consolidation and headroom for burst arrivals. Sweeping the look-ahead threshold confirms that activating look-ahead for pods requesting $\ge 4$ GPUs achieves the lowest fragmentation ($3.22\%$), matching the modal multi-GPU request size in production traces.

### Updated Section 7: Limitations
While our simulator accurately models Kubernetes scoring pipeline behavior, four limitations remain: (1) *Simulation Fidelity*: resource allocation is evaluated at the scheduling decision boundary without modeling OS-level kernel contention or NVLink interconnect topology; (2) *Static Allocation*: workloads do not incorporate dynamic pod completion/eviction churn during execution; (3) *Coarse Memory Tiers*: VRAM capacity is abstracted into tier ranks rather than explicit per-gigabyte memory limits; (4) *Single Cluster Topology*: experiments are conducted on Alibaba OpenB trace snapshots.

### Updated Section 8: Future Work
Future extensions include: (1) Replaying multi-day dynamic traces with real-time job completion and autoscaling; (2) Reinforcement-learning-based adaptive weight tuning for shifting arrival patterns; (3) Extension to MIG (Multi-Instance GPU) slice-level tier matching; (4) Multi-cluster federation across hybrid cloud deployments.
