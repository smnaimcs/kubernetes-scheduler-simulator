# Response to Reviewer

**Journal:** Future Generation Computer Systems  
**Manuscript Number:** FGCS-D-26-03340  
**Manuscript Title (revised):** Tier-matched bin-packing with look-ahead anti-fragmentation for GPU scheduling in heterogeneous Kubernetes clusters: a consolidation-first trade-off study

**Previous title:** Mitigating GPU fragmentation in heterogeneous Kubernetes clusters via tier-matched bin-packing with look-ahead anti-fragmentation

---

We would like to express our sincere and heartfelt gratitude to the reviewers and the editor for their meticulous evaluation of our manuscript and for providing such insightful, constructive, and detailed comments. The depth of critical engagement demonstrated in the review reports reflects a genuine commitment to scholarly rigor, and we are truly grateful for the time and expertise invested in this review process.

All new quantitative results referenced below are drawn from the revision experiment package `fgcs_reviewer_experiments/` (experiments **E1–E10**). Canonical numeric findings are those reported in `fgcs_reviewer_experiments/README.md` “Key numeric findings,” cross-checked against `fgcs_reviewer_experiments/results/processed/`.

---

## Reviewer #1

### Comment 1

> The verifiability of this work is outstanding. Publishing the code, using a fixed random seed (seed=42), and replacing random Kubernetes tie-breakers with a deterministic lexicographic rule makes this highly verifiable… However, while this deterministic lexicographic rule based on the node name is fantastic for experimental consistency, a reviewer or practitioner might point out that in a live production environment, this could create artificial hardware hotspots… A brief discussion acknowledging this trade-off would be beneficial.

**Response:**

We appreciate the reviewer’s careful reading of our determinism design and agree that a fixed lexicographic tie-break can, in principle, concentrate placements on alphabetically earlier node names when scores collide.

To test whether this risk materialises under our scoring function, we ran **E9** (`results/processed/E9_determinism.csv`; detail in `E9_determinism_detail.json`). Identical seeds repeated twice produced **bit-identical** decision hashes for every seed tested. Separately, ascending versus descending node-list order produced **identical placements** (L1 placement difference = 0; e.g., seed 42: 208 nodes / 3.61% frag in both orders), because ties are broken on a stable node serial rather than list position. In other words, the hotspot concern is real in principle for name-ordered lexicographic rules, but the simulator shows **no ordering-induced skew** under our score + serial tie-break.

| Seed | Bit-identical repeats | Asc/desc identical placements | Nodes (asc=desc) | Frag (asc=desc) |
|------|-----------------------|-------------------------------|------------------|-----------------|
| 42 | Yes | Yes | 208 | 3.61% |
| 2024 | Yes | Yes | 199 | 2.51% |

**(Section 6 Limitations; §5.11 Determinism).** We now state explicitly that production clusters should prefer randomised or least-loaded tie-breaks among equal scores to avoid long-term hardware wear or NIC saturation, even though our controlled runs show no ordering-induced imbalance.

**Caveat:** E9 probes score-tie behaviour in simulation; it does not measure physical hardware wear or network saturation on a live fleet.

---

### Comment 2

> Regarding your utilization ceiling mechanism, you mention that the soft penalty of 0.40 past 85% utilization is broadly consistent with strategies in El Kafhali's survey. However, readers will likely ask why exactly a 0.40 penalty was chosen, and why exactly the threshold is set at 85%…

**Response:**

We thank the reviewer for pressing for a concrete justification of the ceiling threshold and penalty; these values were originally chosen **empirically** on the Alibaba OpenB–mirrored synthetic workload (not as an industry standard), and we have now backed that choice with a sensitivity sweep.

**E5** (`results/processed/E5_weight_sensitivity.csv`; plots `E5_ceiling_sensitivity.png`, `E5_weight_sensitivity_heatmap.png`) sweeps ceiling ∈ {80%, 85%, 90%} and penalty ∈ {0.30, 0.40, 0.50} at fixed weights (0.50, 0.30, 0.20):

| Setting | Frag rate | Active nodes |
|---------|-----------|--------------|
| Ceiling 80% | 3.33% | 206 |
| Ceiling **85%** (default) | **3.61%** | **208** |
| Ceiling 90% | 2.64% | 198 |
| Penalty **0.30** | **5.66%** | 221 |
| Penalty **0.40** (default) | **3.61%** | **208** |
| Penalty **0.50** | **0.81%** | 214 |

Across the full weight grid, fragmentation remains in **2.95–3.88%**. Softening the penalty to 0.30 raises frag to 5.66%; strengthening it to 0.50 lowers frag to 0.81% but weakens the intended burst headroom. The default (85%, ×0.40) sits in the middle of this trade-off and was retained as the operating point calibrated on OpenB-like demand.

**(§5.8 Parameter sensitivity / Fig 7; §3.2 ceiling rationale).**

---

### Comment 3

> Your strategy also applies a 1.5× bonus to steer CPU-only pods toward nodes with zero active GPU resources… clarify what happens if the cluster experiences a massive surge in CPU-only tasks that exhausts all zero-GPU nodes… soft fallback… or… strictly quarantines them.

**Response:**

We agree that the CPU-steering rule needs an explicit overflow policy, and we thank the reviewer for identifying the ambiguity.

**E8** (`results/processed/E8_cpu_fallback.csv`) stressed the cluster with **600 CPU-heavy pods** against **310 CPU-only nodes** (plus 1,213 GPU nodes). After CPU-only capacity was exhausted, **112 pods (18.7%) landed on GPU nodes**. The mechanism is therefore **soft fallback with penalty**, not quarantine: CPU-only nodes receive a 1.5× soft bonus, which implies a relative score factor of **0.667** on GPU nodes for CPU-only pods. Placement remained **100%**.

| Metric | Value |
|--------|-------|
| CPU pods on GPU nodes | 112 / 600 (**18.7%**) |
| Soft bonus on CPU-only nodes | 1.5× |
| Implied relative score on GPU nodes | **0.667** |
| Pods scheduled | 100% |

**(§3.3 CPU-only overflow policy; §5.10).**

**Caveat:** E8 is a controlled surge scenario in the Python score simulator; it does not replay live kubelet eviction or CPU throttling side-effects on GPU nodes.

---

### Comment 4

> …To slightly broaden the theoretical context of your related work… briefly mention how deterministic allocation strategies in the cloud share challenges with task offloading at the edge… “Deterministic Task Offloading and Resource Allocation in the IoT-Edge-Cloud Continuum” and “Scalable Deterministic Task Offloading and Resource Allocation in the IoT-Edge-Cloud Continuum”.

**Response:**

We thank the reviewer for the suggested continuum references and for noting that deterministic allocation is a shared challenge across cloud and edge settings.

We have added a short bridging paragraph in Related Work / Future Work that situates our score-path determinism alongside deterministic task-offloading and resource-allocation results in the IoT–Edge–Cloud continuum, citing the two recommended papers without shifting the paper’s Kubernetes focus.

**(§2.4 Deterministic allocation in the IoT–Edge–Cloud continuum).**

No new experiment was required for this bibliographic expansion.

---

### Comment 5

> …you are currently comparing a highly optimized, consolidation-first algorithm against Kubernetes' default LeastAllocated policy… I highly recommend adding a "Naive Bin-Packing" baseline… to isolate exactly how much value your specific look-ahead logic adds on top of basic consolidation.

**Response:**

We fully agree that LeastAllocated is a spread-first foil and that a packing baseline is required to isolate our heuristics.

We added a **Naive Bin-Packing (NaiveBP)** baseline and a component ablation in **E3** (`results/processed/E3_ablation.csv`; `plots/E3_ablation_bar.png`) and multi-seed packing baselines in **E4** (`results/processed/E4_baselines.csv`; `plots/E4_baselines_bar.png`).

**E3 (seed 42) ablation:**

| Variant | Frag | Active nodes | Latency (ms) |
|---------|------|--------------|--------------|
| NaiveBP | **0.54%** | 344 | 241 |
| Bin-packing alone (BP) | **1.57%** | 341 | 366 |
| BP + look-ahead | 1.57% | 341 | 371 |
| BP + tier-matching | 1.61% | 307 | 478 |
| **Full stack (proposed)** | **3.61%** | **208** | 567 |

Naive / packing-only variants achieve the lowest raw fragmentation, but the **full stack uniquely minimises the active footprint** (208 vs 307–344 nodes). The ceiling, tier, and look-ahead mechanisms deliberately trade a few points of residual fragmentation for consolidation and burst headroom—exactly the isolation the reviewer requested.

**E4 multi-seed frag means:** NaiveBP **0.55%**, proposed **2.92%**, default **43.5%**; proposed active nodes **~206** vs NaiveBP **~341**.

![E3](fgcs_reviewer_experiments/plots/E3_ablation_bar.png)

**(§5.3 Ablation / Table 5; §5.2 Packing baselines / Table 4; Abstract rewritten).**

---

### Comment 6

> …your bin-packing composite score relies on fixed weights (0.50 for GPU, 0.30 for CPU, 0.20 for Memory)… how sensitive the fragmentation rate is to these specific weights… tweaking the weights by ±0.10…

**Response:**

We appreciate the call for a weight-sensitivity analysis and have performed exactly that sweep.

**E5** (`results/processed/E5_weight_sensitivity.csv`; `plots/E5_weight_sensitivity_heatmap.png`) varies \((w_{\mathrm{GPU}}, w_{\mathrm{CPU}}, w_{\mathrm{Mem}})\) around the OpenB-calibrated default (0.50, 0.30, 0.20). Across the grid, fragmentation stays in a narrow band of **2.95–3.88%**, with active nodes between 203 and 217. The default point yields 3.61% frag / 208 nodes—well inside the stable region—so conclusions are not brittle to ±0.10 weight perturbations.

| Weights (GPU, CPU, Mem) | Frag | Active nodes |
|-------------------------|------|--------------|
| (0.40, 0.30, 0.30) | 2.95% | 203 |
| (0.50, 0.30, 0.20) default | 3.61% | 208 |
| (0.60, 0.20, 0.20) | 3.88% | 217 |
| Full grid range | **2.95–3.88%** | 203–217 |

**(§5.8 / Fig 7).**

---

### Comment 7

> …real Kubernetes clusters are messy—pods get evicted, jobs crash, and network bottlenecks occur… how your algorithm handles cluster churn… if large multi-GPU jobs finish unpredictably… how the system recovers over time.

**Response:**

We share the reviewer’s concern about static evaluation and thank them for pushing for a churn study.

**E6** (`results/processed/E6_churn.csv`; `plots/E6_recovery_curve.png`) injects 5–20% pod eviction plus 1–3 node failures under Poisson arrivals, then reschedules replacements. Peak fragmentation after failure stays in **4.37–6.26%** (≈4.4–6.3%). Mean time to restore replacement placements is approximately **1.5 ms at 5% eviction, ~16 ms at 10%, and ~73 ms at 20%**.

| Eviction | Nodes failed | Peak frag after failure | Time to restore (ms) |
|----------|--------------|-------------------------|----------------------|
| 5% | 1–3 | 4.37–4.39% | ~1.5–1.6 |
| 10% | 1–3 | 4.91–4.92% | ~16.2 |
| 20% | 1–3 | 6.24–6.26% | ~71–73 |

![E6](fgcs_reviewer_experiments/plots/E6_recovery_curve.png)

**(§5.9 / Fig 8; Section 6 Limitations).**

**Caveat:** E6 models simulator-injected eviction and node failure, **not** full Kubernetes control-plane failure replay, and **network instability per se is not modelled** (listed as a limitation).

---

## Reviewer #2

### Comment 1

> The manuscript does not clearly explain the difference between fractional GPU sharing and exclusive allocation. It does not show why the proposed scheduler is needed, especially since previous work, like FGD [10], has already handled similar fragmentation issues.

**Response:**

We acknowledge that the fractional-versus-exclusive distinction—and therefore the need for a separate exclusive-allocation score path—was insufficiently crisp in the submitted draft.

We are expanding **Section 2.1** with an explicit paragraph stating that FGD targets **fractional / GPU-sharing** placements via a continuous fragmentation gradient, whereas our scheduler addresses **exclusive integer GPU assignment** (a job receives whole GPUs or none) across multi-tier nodes, with an \(O(1)\) look-ahead remainder suitable for the synchronous kube-scheduler score path. Empirically, we now compare the proposed policy **directly against FGD** (and BFE) in **E2** (OpenB, 8,152 tasks) and **E4** (multi-seed packing baselines): on the synthetic multi-seed suite, FGD/GPU-Packing achieve ~0.57% mean frag with ~338 active nodes, while the proposed stack reports **2.92% frag but ~206 active nodes**—i.e., a different operating point optimised for exclusive-allocation consolidation rather than a duplicate of FGD.

**(§2.1 Fractional vs exclusive; §5.2 Table 4; §5.5 Table 6).**

**Caveat:** FGD and BFE in our Python harness are faithful packing approximations of the Go plugins, not line-by-line ports of production gradient machinery (`README.md` Known limitations).

---

### Comment 2

> Using the same synthetic 500-pod workload is weak… Not comparing the scheduler to other advanced schedulers, such as FGD and BFE, makes it difficult to understand the meaning of the reported performance metrics (like "63.2% reduction").

**Response:**

We agree that a single synthetic workload without advanced packing baselines made the original “63.2%” figure hard to interpret, and we have substantially broadened the evaluation.

- **E1** (`E1_multiseed.csv`, `E1_multiseed_summary.csv`; `plots/E1_multiseed_boxplot.png`): five seeds {42, 7, 123, 2024, 999}. Mean±std fragmentation: **43.49±0.82% (default) → 2.92±0.50% (proposed)**; active nodes **454.8±6.0 → 206.0±6.4**.
- **E2** (`E2_openb_replay.csv`; `plots/E2_openb_comparison.png`): full OpenB default trace, **8,152 tasks**, with proposed / FGD / BFE / default.
- **E4** (`E4_baselines.csv`): FGD, BFE, Best-Fit, Dot-Product, NaiveBP, GPU-Packing, and default.

![E1](fgcs_reviewer_experiments/plots/E1_multiseed_boxplot.png)

We are also revising the abstract/highlights so that fragmentation gains against LeastAllocated are not presented as comparable to FGD’s packing-baseline numbers (see also Reviewer #4, Comment 4).

**(§5.1, §5.5, §5.2).**

**Caveat:** BFE (and FGD) were **re-implemented as packing approximations inside the Python simulator** for fair, multi-seed comparison; they are not a verbatim port of the original Go schedulers.

---

### Comment 3

> The manuscript does not analyze how the scheduler performs during extreme network instability or when "hotspot" node failures happen…

**Response:**

We thank the reviewer for highlighting failure and instability behaviour as a production-critical concern.

**E6** evaluates **hotspot-like node failures** (1–3 nodes marked failed) combined with eviction under Poisson arrivals. Peak frag remains **4.37–6.26%**, with recovery of replacement placements in ~1.5 / 16 / 73 ms at 5 / 10 / 20% eviction (see table under Reviewer #1, Comment 7; `E6_churn.csv`, `E6_recovery_curve.png`).

**(§5.9; Section 6).**

**Caveat:** **Network instability per se is not modelled** (no link loss, partition, or CNI failure injection). We list network-path instability as an explicit limitation and as future work; E6 covers node failure and pod churn only inside the simulator.

---

### Comment 4

> The paper promotes a "consolidation-first" policy but then introduces a "utilization ceiling" to avoid hotspots. This creates a logical inconsistency… the manuscript does not effectively measure this trade-off.

**Response:**

We appreciate the reviewer’s identification of an apparent consolidation-versus-ceiling tension and agree it must be measured, not only asserted.

**E3** and **E5** quantify the trade-off directly. Bin-packing alone achieves **1.57% frag on 341 nodes**, while the full stack (with ceiling + tier + look-ahead) reports **3.61% frag on 208 nodes**—a small frag increase purchased for strong consolidation. E5 further shows that tightening the penalty from 0.30→0.50 moves frag from **5.66%→0.81%**, and ceiling 80/85/90% yields **3.33 / 3.61 / 2.64%**. The ceiling is therefore not a return to LeastAllocated spreading; it is a soft guard that leaves burst headroom while the bin-packing term still drives consolidation.

| Policy | Frag | Active nodes |
|--------|------|--------------|
| BP alone | 1.57% | 341 |
| Full stack | **3.61%** | **208** |
| Penalty 0.30 / 0.40 / 0.50 | 5.66 / 3.61 / 0.81% | 221 / 208 / 214 |

**(§5.3–5.4, §5.8; §3.2).**

---

### Comment 5

> The abstract claims this scheduler is a "viable drop-in replacement for production," but it does not provide any testing to support this claim.

**Response:**

We accept this criticism: the submitted abstract overstated production readiness.

We are **softening** the abstract (and related Conclusion wording) from “viable drop-in replacement for production” to:

> *designed as a drop-in plugin, validated in simulation and on the OpenB trace; production validation is future work.*

Supporting simulation evidence remains **E10** (latency characterisation, simulation-only) and **E2** (8,152-task OpenB replay). We do **not** claim live-cluster validation.

**(Abstract + §7 Conclusion; Section 6 Limitations).**

---

### Comment 6

> The scheduler is only compared to the default Kubernetes scheduler. It is necessary to re-run experiments using the Alibaba OpenB trace and include comparisons with FGD [10] and BFE [13]…

**Response:**

We agree and have re-run the evaluation accordingly.

**E2** replays the full OpenB default trace (**8,152 tasks**) against proposed, FGD, BFE, and default kube scoring (`E2_openb_replay.csv`; `E2_openb_comparison.png`). **E4** adds multi-seed FGD / BFE / Best-Fit / Dot-Product / NaiveBP baselines on the synthetic suite.

An earlier reading of E2 looked as if FGD/BFE were “broken” (100% frag) while E4 reported ~0.57%. Diagnosis (`logs/E2_diagnosis.md`) showed the **primary ratio** `frag = partial_free / total_free` is **saturation-degenerate**: when packing leaves `empty_node_free_gpus = 0`, the ratio hits 100% even if absolute stranded capacity is tiny. We **kept the primary ratio unchanged** for E1/E3/E4 continuity and added Fix A fields (`stranded_free_gpus`, `empty_node_free_gpus`, `frag_stranded_over_capacity`). Under that reading, FGD’s 100% ratio corresponds to only **35 stranded free GPUs (0.56% of capacity)** at 99.44% util—not a worse packer than default.

| Scheduler (E2 OpenB) | Frag ratio % | Stranded free GPUs | Stranded/cap % | Empty-node free | GPU util % | Pods sched % | Latency (ms) |
|----------------------|--------------|--------------------|----------------|-----------------|------------|--------------|--------------|
| Proposed | 88.51 | 339 | 5.46 | 44 | 93.83 | **81.07** | 5748 |
| FGD | 100.0† | **35** | **0.56** | **0** | 99.44 | 85.11 | 4109 |
| BFE | 100.0† | **48** | **0.77** | **0** | 99.23 | 84.95 | 3862 |
| Default | 31.37 | 16 | 0.26 | 35 | 99.18 | **88.22** | 5707 |

† `saturation_degenerate=True` (all remaining free GPUs sit on partial nodes).

**E2b** (`E2b_throughput.csv`) accounts for the pods-scheduled gap: the 85% ceiling is **soft score only** (`rej_ceiling_hard = 0`). Proposed rejects **1,543** pods vs default **960**, almost all `gpu_cpu_mem_joint` no-fit from multi-resource residuals under exclusive `num_gpu` packing (OpenB exclusive demand 7,433 vs capacity 6,212).

**D1 / D2 diagnostics** (`logs/E2_diagnostics_D1_D2_D3.md`) test whether this loss is fixable:

| Diagnostic | Config | Pods sched % | vs baseline |
|------------|--------|--------------|-------------|
| proposed baseline | w=(0.50,0.30,0.20), tier on | **81.07** | — |
| **D1** GPU-only weights | w=(1.0,0,0), full stack else | **79.42** | **worse** (does not recover ≥85%) |
| **D2** no tier | disable_tier=True | **81.07** | **identical** (OpenB `gpu_spec` mostly empty) |

**Neither D1 nor D2 recovers throughput to ≥85%.** We therefore **do not change default weights** and treat the gap as **intrinsic to consolidation-first packing under heterogeneous joint GPU/CPU/memory demand** on this exclusive OpenB replay—a **first-class limitation** (Section 6), not a tuning oversight.

**D3 latency normalization** (`E2c_latency_normalized.csv`): OpenB per-scheduled-pod simulation latency is proposed **0.866 ms** vs default **0.759 ms** (~14% higher), so the wall-clock gap is not only a throughput confound.

![E2](fgcs_reviewer_experiments/plots/E2_openb_comparison.png)

On the unsaturated synthetic suite (**E4**), the same FGD/BFE code yields **0.57% / 0.86%** frag (unchanged by Fix A), while the proposed policy uniquely minimises active nodes (~206 vs ~314–455).

**(§5.5–5.7 Tables 6–7 Figs 5–6; Section 6 intrinsic throughput limitation).**

**Caveat:** FGD/BFE remain **Python packing approximations** (not production Go binaries). We report both the ratio and absolute stranded metrics so saturation does not overstate packing failure.

---

### Comment 7

> The synthetic workload is insufficient… should include variable pod inter-arrival times, job duration distributions, and different node profiles. Real production environments rarely have a static and uniform arrival pattern.

**Response:**

We agree that a static, uniform arrival pattern is unrealistic for a full-length article.

Beyond the five-seed synthetic suite (**E1**) and full OpenB replay (**E2**), **E6** varies arrival processes (**Poisson, uniform, bursty**) under churn and reports recovery behaviour (`E6_churn.csv` rows `arrival_poisson` / `arrival_uniform` / `arrival_bursty`). Peak post-failure frag remains ~4.91% with ~16 ms restore under the 10% eviction setting across these arrival patterns. Workload GPU-request distributions for both synthetic and OpenB are characterised in **E7** (see Reviewer #4, Comment 10).

**(§5.9; §4 Table 2 / E7).**

**Caveat:** Job *runtime* completion distributions beyond eviction/replacement are still simplified in the score simulator; full JCT traces remain future work.

---

## Reviewer #4

### Comment 1 (Major)

> Insufficient Evaluation Robustness — The evaluation relies on a single synthetic 500-pod workload generated with a single random seed… run at least five random seeds (reporting variance) or replay a substantial portion of the actual trace…

**Response:**

We thank the reviewer for insisting on multi-seed variance and trace-scale validation; this was the clearest evaluation gap in the submission.

We now report both:

**E1 — five seeds** (`E1_multiseed_summary.csv`):

| Policy | Frag mean±std | Active nodes mean±std | GPU util mean±std |
|--------|---------------|-----------------------|-------------------|
| Default | **43.49±0.82%** | **454.8±6.0** | 17.6±0.8% |
| Proposed | **2.92±0.50%** | **206.0±6.4** | 19.9±0.5% |

**E2 — full OpenB default trace, 8,152 tasks** (`E2_openb_replay.csv`), with proposed / FGD / BFE / default (corrected saturation-aware table under Reviewer #2, Comment 6). On OpenB, proposed schedules **81.07%** of pods vs default **88.22%**; **E2b** shows joint GPU/CPU/memory no-fit (not ceiling). **D1/D2** confirm the gap is **not** fixed by GPU-only weights (79.42%) or disabling tier (81.07% unchanged)—intrinsic consolidation-first limitation under heterogeneous demand.

![E1](fgcs_reviewer_experiments/plots/E1_multiseed_boxplot.png)

**(§5.1 Table 3; §5.5–5.6; Abstract; Section 6).**

---

### Comment 2 (Major)

> Missing Ablation Study — …isolate the marginal contribution of each… bin-packing alone, bin-packing plus look-ahead, bin-packing plus tier-matching, and the full stack.

**Response:**

We agree that an ablation was essential and have added the exact five-row design requested.

**E3** (`E3_ablation.csv`; `E3_ablation_bar.png`), seed 42:

| Variant | Frag | Active nodes | Latency (ms) |
|---------|------|--------------|--------------|
| Bin-packing alone (BP) | 1.57% | 341 | 366 |
| BP + look-ahead | 1.57% | 341 | 371 |
| BP + tier-matching | 1.61% | 307 | 478 |
| Full stack (proposed) | **3.61%** | **208** | 567 |
| NaiveBP | 0.54% | 344 | 241 |

Look-ahead alone does not change the seed-42 BP point estimate; tier-matching reduces nodes (341→307); the full stack (ceiling + tier + look-ahead) further consolidates to **208 nodes** at the cost of higher residual frag. This clarifies that the original LeastAllocated-relative gain was driven primarily by moving from spread-first to packing, while our additional mechanisms buy consolidation/headroom rather than further raw-frag reduction.

**Table 5 of the revised manuscript also adds a D2 row** (full stack with tier-matching disabled) on OpenB: pods scheduled, rejects, frag ratio, stranded GPUs, and util are **identical** to the full stack (**81.07%** / 1543 / 88.51% / 339 / 93.83%), because OpenB pods mostly lack `gpu_spec`. Tier-matching therefore helps on the multi-tier synthetic suite but is a **no-op on single-tier OpenB**.

![E3](fgcs_reviewer_experiments/plots/E3_ablation_bar.png)

**(§5.3 Table 5 includes E3 + D2; Fig 2 trade-off scatter).**

---

### Comment 3 (Major)

> Inadequate Baseline Comparisons — …A packing-based baseline (e.g., Best-Fit, GPU-Packing) is needed… Without this, the 63.2% reduction is difficult to interpret.

**Response:**

We thank the reviewer for requiring packing baselines and have added them in **E3** and **E4**.

**E4 multi-seed means** (`E4_baselines.csv`; `E4_baselines_bar.png`) — **unchanged by Fix A** (primary `fragmentation_rate` definition identical; additive saturation fields unused at ~21% util):

| Baseline | Frag mean | Active nodes mean |
|----------|-----------|-------------------|
| NaiveBP | **0.55%** | 340.8 |
| GPU-Packing / FGD | **0.57%** | 337.6 |
| BFE | 0.86% | 374.2 |
| BestFit | **1.72%** | 340.4 |
| **Proposed** | **2.92%** | **206.0** |
| DotProduct | 16.8% | 314.2 |
| Default | 43.5% | 454.8 |

Packing baselines occupy the **0.55–1.72%** frag band. The proposed policy’s **2.92%** frag is higher, but it is preferable when the objective includes consolidation: **~206 vs ~338–341 active nodes** (~39% fewer nodes than NaiveBP/BestFit). We now frame the contribution as **exclusive-allocation consolidation with controlled residual fragmentation**, not as a raw-frag win over packing oracles. The earlier E2 “FGD = 100% frag” figure was a **saturation artefact of the ratio metric**, not evidence that the E4 FGD baseline is mis-implemented; after Fix A, FGD’s absolute stranded capacity on OpenB is **35 GPUs (0.56% of capacity)**.

![E4](fgcs_reviewer_experiments/plots/E4_baselines_bar.png)

**(§5.2 Table 4 Fig 4; old Fig 5 removed; Abstract/Highlights rewritten).**

---

### Comment 4 (Major)

> Overstated Claims — The 63.2% reduction is measured against the default scheduler, whereas FGD's 49% reduction was against packing baselines… Make this caveat much more prominent or include a packing baseline for fair comparison.

**Response:**

We accept that the original abstract, highlights, and Figure 5 oversold an apples-to-oranges comparison, and we thank the reviewer for insisting that the caveat be moved out of a buried subsection.

**Recomputed headlines (E1/E4 multi-seed):**

| Comparison | Metric | Value |
|------------|--------|-------|
| Proposed vs default | Relative frag reduction | **(43.49−2.92)/43.49 ≈ 93.3%** |
| Proposed vs NaiveBP (packing) | Frag | **2.92% vs 0.55%** (proposed *higher*) |
| Proposed vs BestFit | Frag | **2.92% vs 1.72%** (proposed *higher*) |
| Proposed vs NaiveBP | Active-node reduction | **(340.8−206.0)/340.8 ≈ 39.6%** |
| Proposed vs default | Active-node reduction | **(454.8−206.0)/454.8 ≈ 54.7%** |

Against packing baselines, there is **no fragmentation-percentage improvement** to report; the honest packing-relative headline is the **~39.6% active-node consolidation** (with residual frag 2.92% vs ~0.55–1.72%). We are therefore:

1. Removing or heavily caveating the **63.2%** claim in the Abstract, Highlights, §6.4.1 title, Conclusion, and **Figure 5** caption;
2. Stopping any visual juxtaposition of our LeastAllocated-relative percentage with FGD’s packing-relative 49%;
3. Elevating the packing-baseline comparison and the consolidation metric as primary claims.

**(Abstract, Highlights, §5.2–5.4, Conclusion; old Fig 5 removed).**

---

### Comment 5 (Minor)

> Scheduling Latency Claims — The reported 8.6% latency improvement is measured in a pure-Python simulation… The claim should be tempered or validated on a live cluster.

**Response:**

We agree that the 8.6% latency improvement was overstated for a simulation-only measurement, and new runs do not support advertising a latency *win*.

**E10** (`E10_latency.csv`), **simulation-only** per-pod score-loop times (ms):

| Policy | p50 | p95 | p99 |
|--------|-----|-----|-----|
| Default | 0.61 | 1.18 | 1.30 |
| Proposed | **1.30** | **1.49** | **1.53** |
| FGD | 0.71 | 0.84 | 0.87 |
| BestFit | 0.76 | 0.91 | 0.95 |

The proposed score path is **slower** than default in this harness (richer per-node scoring), remaining sub-millisecond to low-millisecond at the percentiles above. **D3** (`E2c_latency_normalized.csv`) normalises by pods scheduled: on OpenB, proposed **0.866 ms/pod** vs default **0.759 ms/pod**; on synthetic seed 42, **1.503 vs 0.835 ms/pod**. We temper all latency claims, label them **simulation-only**, and remove the Abstract’s “8.6% lower latency” statement. Live kube-scheduler / API-server validation is future work.

**(Abstract; §5.12 Table 8; Highlights; Section 6).**

---

### Comment 6 (Minor)

> Arbitrary Parameter Choices — The scoring weights (0.50/0.30/0.20), 85% utilisation ceiling, and ×0.40 penalty lack sensitivity analysis…

**Response:**

We thank the reviewer for requesting a parameter justification; this is the same evidence as Reviewer #1, Comments 2 and 6.

**E5** shows weight-grid frag in **2.95–3.88%**, ceiling 80/85/90% → **3.33 / 3.61 / 2.64%**, and penalty 0.30/0.40/0.50 → **5.66 / 3.61 / 0.81%** (`E5_weight_sensitivity.csv`; `E5_ceiling_sensitivity.png`, `E5_weight_sensitivity_heatmap.png`). Defaults were **empirically** calibrated on OpenB-like demand and sit inside the stable region.

**(§5.8).**

---

### Comment 7 (Minor)

> Look-Ahead Threshold — The mechanism only activates for pods ≥4 GPUs… Justify this threshold empirically or apply it more broadly.

**Response:**

We appreciate the request for an empirical threshold justification.

**E6** includes an explicit look-ahead threshold sweep (`E6_churn.csv` rows `lookahead_thresh_2` vs `lookahead_thresh_4`):

| Threshold | Initial frag | Peak frag (10% evict, 2 failures) | Hotspots (util>90%) | Restore (ms) |
|-----------|--------------|-----------------------------------|---------------------|--------------|
| **2** | **2.64%** | 4.18% | **122** | 31.9 |
| **4** (default) | **3.61%** | 4.91% | **106** | 16.2 |

Threshold 2 yields lower initial fragmentation but **more hotspots** (122 vs 106). We retain ≥4 as the default operating point for large-job headroom and discuss the 2-vs-4 trade-off in the revised text.

**(§5.9; Section 6 look-ahead heuristic limitation).**

**Caveat:** The sweep compares thresholds 2 and 4 under one churn setting; a fuller factorial over 3-GPU requests and more seeds is left as future work.

---

### Comment 8 (Minor)

> Multi-Tenant Fairness — The paper discusses fairness-oriented schedulers (ASTRAEA) but does not address fairness for the proposed scheduler… Acknowledge this gap.

**Response:**

We agree that our utilisation ceiling provides approximate burst headroom, not genuine multi-tenant QoS isolation or long-term GPU-time fairness in the ASTRAEA sense.

We now state explicitly that **ASTRAEA-style fairness is orthogonal** to our exclusive-allocation consolidation objective and list fair multi-tenant scheduling as **future work** (Section 8.2), while retaining ASTRAEA as related context in Section 2.4.

**(Section 6 Limitations / Future Work).**

---

### Comment 9 (Minor)

> Operational Power Savings — The 28.4% node consolidation does not automatically translate to power savings without additional orchestration (node draining, power-down)…

**Response:**

We thank the reviewer for this important operational clarification and accept the point without reservation.

Node consolidation in our results is a **placement footprint** metric only. Realising power savings requires draining idle nodes and powering them down (or autoscaling the node pool)—orchestration that our scheduler does not perform. We are removing any implication that consolidation ≡ energy reduction and adding this to **Section 8.1 Limitations**. Updated consolidation figures (E1: ~54.7% fewer active nodes vs default; ~39.6% vs NaiveBP) are likewise footprint-only.

**(Section 6; Abstract; §7).**

---

### Comment 10 (Minor)

> Workload Characterisation — Section 4.2 is too brief. Provide a detailed breakdown of the GPU request distribution (1-GPU, 2-GPU, 4-GPU, 8-GPU counts)…

**Response:**

We agree that Section 4.2 needed a quantitative GPU-request breakdown.

**E7** (`E7_workload_distribution.csv`; `E7_gpu_request_hist.png`):

| GPU request | Synthetic 500 (count / %) | OpenB 8,152 (count / %) |
|-------------|---------------------------|-------------------------|
| 0 | 45 / **9.0%** | 1,088 / **13.4%** |
| 1 | 157 / **31.4%** | 6,989 / **85.7%** |
| 2 | 111 / **22.2%** | 16 / **0.2%** |
| 4 | 126 / **25.2%** | 15 / **0.2%** |
| 8 | 61 / **12.2%** | 44 / **0.5%** |

![E7](fgcs_reviewer_experiments/plots/E7_gpu_request_hist.png)

The synthetic suite is intentionally multi-GPU-heavy to stress fragmentation; OpenB is 1-GPU-dominated. We discuss both profiles so readers can judge representativeness.

**(§4 Table 2).**

---

### Comment 11 (Minor)

> References and Formatting — Engage more deeply with HAMi and recent adaptive works (AdaGap, OEF). Correct formatting glitches (stray text `[[83, 748, ...]]` and image-coordinate placeholders).

**Response:**

We thank the reviewer for the bibliographic and production-quality notes.

We are (i) expanding Related Work / Future Work engagement with **HAMi** (CNCF sandbox GPU virtualisation middleware and its bin-packing/spread policies), **AdaGap** (adaptive gap-aware / RL-oriented scheduling), and **OEF** (joint efficiency–fairness in heterogeneous GPU clusters), beyond the brief mentions in the submitted draft; and (ii) scrubbing production artefacts—stray numeric arrays such as `[[83, 748, …]]` and any residual image-coordinate placeholders—from the camera-ready sources. Exact PDF line anchors for those artefacts were not machine-stable across Editorial Manager rendering; the fixes will be verified in the revised PDF before resubmission.

**(§2.3–2.4; camera-ready formatting pass).**

---

### Conclusion (Reviewer #4)

> This is a promising and practically motivated paper, but the evaluation falls short of the claims. I recommend Major Revision with the three must-fix issues: (1) multiple random seeds or full trace replay, (2) ablation study, and (3) packing-based baseline comparison.

**Response:**

We are grateful for the clear major-revision roadmap. All three must-fix items are now addressed with new experiments: **(1)** E1 five-seed variance + E2 full OpenB 8,152-task replay; **(2)** E3 five-row ablation; **(3)** E3/E4 packing baselines including NaiveBP, Best-Fit, GPU-Packing/FGD, and BFE. We have also tempered overstated abstract claims (drop-in production readiness, 63.2% vs FGD’s 49%, simulation latency “improvement”) and expanded limitations accordingly. We believe these revisions substantially strengthen the contribution for FGCS.

---

## Summary of Changes

| # | Location (Section/Fig/Table) | Change | Triggered by |
|---|---|---|---|
| 1 | Abstract (rewritten) | Softened “viable drop-in replacement for production” → designed as drop-in plugin; simulation + OpenB validation; production validation future work | R2-C5, R4-C5 |
| 2 | Abstract / Highlights | Removed/replaced 63.2% frag and 8.6% latency headlines; cite E1 mean±std and packing-relative consolidation (~39.6% fewer nodes vs NaiveBP) | R4-C1, R4-C4, R4-C5 |
| 3 | Highlights | Same claim hygiene as Abstract (no LeastAllocated-only % juxtaposed with FGD) | R4-C4, R2-C2 |
| 4 | §2.1 | Expanded fractional GPU-sharing vs exclusive allocation paragraph; clarified why FGD does not subsume this setting | R2-C1 |
| 5 | §2.4 | Added IoT–Edge–Cloud deterministic offloading citations (reviewer-suggested papers) | R1-C4 |
| 6 | §2.3 | Deeper engagement with HAMi, AdaGap, and OEF | R4-C11 |
| 7 | §4 Table 2 (E7) | GPU-request distribution for synthetic 500 and OpenB 8,152 (0/1/2/4/8-GPU counts) | R4-C10 |
| 8 | §3.2 / §5.8 | Stated empirical origin of 85% ceiling and ×0.40 penalty; pointed to E5 sweep | R1-C2, R4-C6 |
| 9 | §3.3 / §5.10 | Documented CPU-only **soft fallback** (1.5× bonus; 0.667 relative score on GPU nodes; E8: 18.7% overflow) | R1-C3 |
| 10 | §5.9 / §3.4 | Look-ahead threshold 2 vs 4 discussion (E6) | R4-C7 |
| 11 | §5.1 Table 3 Fig 3 | E1 five-seed results + boxplot | R4-C1, R2-C2, R2-C7 |
| 12 | §5.5–5.7 Tables 6–7 Figs 5–6 | E2 + Fix A saturation metrics; E2b rejection accounting; **D1/D2** show throughput loss intrinsic (81.07%; D1 79.42% worse; D2 identical)—no weight retune | R2-C2, R2-C6, R4-C1 |
| 13 | §5.3 Table 5 (E3+D2) | E3 five-row table (BP, BP+LA, BP+Tier, full, NaiveBP) | R1-C5, R4-C2 |
| 14 | §5.2 Table 4 Fig 4 | E4 BestFit / GPU-Packing / FGD / BFE / NaiveBP / DotProduct; note E2 100% ratio was saturation artefact, E4 FGD 0.57% unchanged after Fix A | R1-C5, R2-C6, R4-C3 |
| 15 | §5.8 Fig 7 | E5 weight / ceiling / penalty sweeps + figures | R1-C2, R1-C6, R4-C6 |
| 16 | §5.9 Fig 8 | E6 eviction + node-failure + arrival-process results | R1-C7, R2-C3, R2-C7 |
| 17 | §5.2–5.4 | Reframed fragmentation claims; elevated packing-baseline comparison | R4-C4, R4-C3 |
| 18 | §5.4 Fig 2 | Clarified consolidation-vs-ceiling trade-off with E3/E5 numbers | R2-C4 |
| 19 | §5.12 Table 8 | Tempered latency claims; E10 + **D3** per-scheduled latency (OpenB 0.866 vs 0.759 ms; synth 1.503 vs 0.835 ms); removed 8.6% improvement | R4-C5 |
| 20 | Old Fig 5 removed; §7 Conclusion | Removed misleading 63.2% vs FGD 49% juxtaposition; note different baselines | R4-C4 |
| 21 | Section 6 Limitations | Lexicographic hotspot; network instability; consolidation ≠ power; fairness; simulation-only latency; FGD/BFE approx.; **intrinsic OpenB throughput gap (D1/D2)** | R1-C1, R2-C3, R2-C5, R2-C6, R4-C1, R4-C5, R4-C8, R4-C9 |
| 22 | Section 6 / §7 Future Work | Live-cluster validation; ASTRAEA-style fairness; power-down orchestration; richer JCT/network failure models | R2-C5, R4-C5, R4-C8, R4-C9 |
| 23 | §7 Conclusion | Aligned claims with revised evaluation (consolidation vs packing; no overstated drop-in/latency) | R2-C5, R4-C4, R4-C5 |
| 24 | Camera-ready formatting | Removed stray `[[83, 748, …]]`-style artefacts and image-coordinate placeholders | R4-C11 |

---

## Comments not fully addressable (with reason)

| Comment | Partial gap | Reason |
|---------|-------------|--------|
| R1-C1 (lexicographic hotspots) | No live hardware-wear / NIC-saturation measurement | E9 shows no ordering-induced placement skew in simulation only |
| R1-C3 / R1-C7 / R2-C3 (CPU overflow; churn; network instability) | No live-cluster or network-failure replay | E6/E8 are simulator injections; **network instability per se is not modelled** |
| R2-C5 / R4-C5 (production drop-in; latency) | No live kube-scheduler validation | E2/E10 are simulation / trace replay; production validation is future work |
| R2-C2 / R2-C6 (FGD/BFE) | Not original Go plugin binaries; E2 ratio 100% at saturation | Python packing approximations; Fix A adds absolute stranded metrics (FGD: 35 GPUs / 0.56% of capacity) |
| R2-C6 / R4-C1 (OpenB throughput) | Proposed schedules fewer pods than default on saturated OpenB | **Intrinsic** after D1/D2: 81.07% vs 88.22%; D1 GPU-only **79.42%** (worse); D2 no-tier **81.07%** (identical). First-class limitation; no weight retune |
| R2-C7 (job duration distributions) | Limited JCT modelling | Arrival processes varied in E6; full duration/JCT distributions remain future work |
| R4-C4 (frag % vs packing baselines) | Cannot claim frag reduction vs NaiveBP/BestFit/FGD | Proposed **2.92%** frag is higher than packing band **0.55–1.72%**; honest packing-relative claim is **~39.6% node consolidation** |
| R4-C8 (multi-tenant fairness) | No fairness metric implemented | Acknowledged as orthogonal future work |
| R4-C9 (power savings) | No energy measurement | Consolidation ≠ power without drain/power-down; stated as limitation |
| R4-C11 (stray-text line numbers) | Exact Editorial Manager line anchors not stable in PDF extract | Formatting scrub scheduled on manuscript source before resubmission |

---

*End of response letter.*
