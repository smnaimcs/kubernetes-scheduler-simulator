# Manuscript Change Plan (Step 1) — PAUSE FOR APPROVAL

**Manuscript ID:** FGCS-D-26-03340  
**Source PDF:** `FGCS-S-26-04466_manuscript.pdf`  
**Evidence spine:** F1–F5 from `fgcs_reviewer_experiments/` (E1–E10, E2b, E2c, D1/D2/D3)

**Spine (honest story):** consolidation-first trade-off study — ~39.6% fewer active nodes vs NaiveBP at higher residual frag; saturated OpenB throughput loss 81.07% vs 88.22% default is intrinsic (D1/D2); per-pod scoring cost 1.14–1.80× default (D3). Not a fragmentation-minimizing or production-ready scheduler.

---

## 0. Title (required change)

| | Text |
|---|---|
| **OLD** | Mitigating GPU fragmentation in heterogeneous Kubernetes clusters via tier-matched bin-packing with look-ahead anti-fragmentation |
| **NEW** | Tier-matched bin-packing with look-ahead anti-fragmentation for GPU scheduling in heterogeneous Kubernetes clusters: a consolidation-first trade-off study |

Rationale: unqualified “mitigating fragmentation” is contradicted by E4 (packing baselines win on frag).

---

## 1. Number map (old → new → source)

| Claim location | OLD | NEW | Source |
|---|---|---|---|
| Abstract / Highlights / Intro / §6.4.1 / Fig 5 / Conclusion | **63.2%** frag reduction (8.74→3.22 vs default) | **DELETE** as headline. Replace with consolidation vs NaiveBP **39.6%** fewer nodes (340.8→206.0) at proposed **2.92±0.50%** frag vs packing **0.55–1.72%** | E1, E4 |
| Abstract / Highlights / §6.4.2 / Conclusion | **28.4%** consolidation (489→350 vs default) | **54.7%** vs default (454.8→206.0) *and* **39.6%** vs NaiveBP (primary packing-relative claim) | E1, E4 |
| Abstract / Highlights / §6.4.3 / Conclusion | **8.6% lower** latency (3416.9→3121.6 ms wall) | **DELETE** “lower latency.” Report per-pod **sim-only**: OpenB **0.866 vs 0.759 ms** (1.14×); synth **1.503 vs 0.835 ms** (1.80×) | E2c/D3, E10 |
| Abstract / Highlights | **100% placement** preserved | **DELETE** for OpenB. Synthetic placement near-complete; OpenB proposed **81.07%** vs default **88.22%**, FGD **85.11%**, BFE **84.95%** | E2, E2b |
| Abstract | “viable drop-in replacement for production” | Soften: drop-in **plugin design**; **sim + OpenB only**; live-cluster **future work** | R2-C5 |
| Table 5 / throughout | seed-42-only head-to-head vs default | Main text: **5-seed mean±std** (E1). Seed-42 only in ablation Table (E3) | R5 |
| §6.4.1 vs FGD 49% | Apples-to-oranges 63.2% vs 49% | Remove juxtaposition; packing-relative framing | R4-C4 |
| §7 / Table 6 “This Work” row | ↓63.2% frag, ↓28.4% nodes, ↓8.6% latency | ↓39.6% nodes vs NaiveBP; 2.92% frag (worse than packing); OpenB throughput caveat | E4, E2 |
| Power implication (§6.4.2 / Conclusion) | Idle nodes → power-down implication | **DELETE** power claim; consolidation ≠ energy without drain | R4-C9 |

**Keep / add (new, not in old MS):**

| Metric | Value | Source |
|---|---|---|
| Proposed vs default frag (multi-seed) | 2.92±0.50% vs 43.49±0.82% | E1 (context only; always with packing baseline) |
| E4 packing band | 0.55–1.72% frag; ~338–374 nodes | E4 |
| E3 full stack (seed 42) | 3.61% frag / **208** nodes vs BP 1.57%/341, NaiveBP 0.54%/344 | E3 |
| E2 stranded GPUs | prop 339 / FGD 35 / BFE 48 / def 16 | E2 Fix A |
| D1 | 79.42% pods scheduled (worse) | E2b |
| D2 | identical to proposed on OpenB | E2b |
| E5 | weights 2.95–3.88%; penalty 0.30→0.50 → 5.66→0.81% | E5 |
| E6 | peak frag 4.37–6.26%; restore ~16 ms @ 10% eviction | E6 |
| E8 | soft fallback; 18.7%; factor 0.667 | E8 |
| E9 | bit-identical; no ordering skew | E9 |

---

## 2. Section-by-section rewrite plan

| # | Old section | Action |
|---|---|---|
| — | **Title** | Replace (see §0) |
| — | **Highlights** | Rewrite 3 bullets: (1) 39.6% consolidation vs NaiveBP at 2.92±0.50% frag (packing 0.55–1.72%); (2) OpenB throughput 81.07% vs 88.22%/85.11% — intrinsic; (3) churn ~16 ms @ 10% eviction; sim-only; no “lower latency” / no 63.2% |
| — | **Abstract** | Replace with target draft (~200 words); both win and loss; title-aligned |
| **1** | Introduction | Keep motivation. Replace contribution list with **C1–C5** (honest). Add explicit trade-off paragraph up front. Delete 63.2/28.4/8.6/100% placement/production drop-in |
| **2** | Related Work | Add: fractional vs exclusive (R2-C1); IoT-Edge deterministic offloading (R1); HAMi, AdaGap, OEF (R4-C11). Cite FGD/BFE as **packing baselines** |
| **3** | (old 3–5 Design) System Design | Keep mechanisms. Add: ceiling rationale (E3/E5); CPU-only overflow (E8); tier = workload-dependent / OpenB no-op (D2). Demote tier from top-line contribution |
| **4** | Dataset / Setup | Rewrite 4.2 with E7 distributions. Seeds {42,7,123,2024,999}. OpenB 8152. Full baseline list. Define frag ratio + saturation degeneracy + stranded-GPU metric |
| **5** | Evaluation (was §6) | Full restructure → **5.1–5.12** as specified (E1 primary multi-seed; E4 primary comparison; E2+E2b+D1 saturation honesty; E10/E2c latency) |
| **6** | Discussion / Limitations (was §8) | Expand to **≥11 bullets** including NEW intrinsic throughput, latency 1.14–1.80×, tier workload-dependence |
| **7** | Contextual comparison (old §7) | Rewrite: no 63.2% vs FGD 49% bar. Qualitative positioning only or consolidation-relative table |
| **8** | Conclusion (was §9) | Consolidation-first trade-off study; future work: live cluster, fairness, power, network replay |
| — | Old §6.4.1–6.4.5 | **Delete** as structured; content redistributed into §5 with packing baselines |

---

## 3. Figures — remove / replace

| Old | Fate | Replacement |
|---|---|---|
| Fig 1 OpenB cluster char | Keep/redraw as cluster context | Optional keep as Fig 1a or move to setup |
| Fig 2 pipeline | Keep/redraw as **architecture** | **New Fig 1** system architecture |
| Fig 3 default vs opt 3-panel (frag/nodes/latency) | **REMOVE** (default-only; latency wall) | — |
| Fig 4 util histograms (489/350) | **REMOVE** or regenerate with E1 means + packing | Prefer drop; trade-off covered by new Fig 2 |
| **Fig 5 related-work 63.2% bar** | **REMOVE permanently** (R6) | — |
| — | **NEW Fig 2** | Consolidation-vs-frag scatter (E3) — **headline figure** |
| — | **NEW Fig 3** | Multi-seed boxplot (E1) ← `E1_multiseed_boxplot` |
| — | **NEW Fig 4** | Baseline bars (E4) ← `E4_baselines_bar` |
| — | **NEW Fig 5** | OpenB stranded-GPU + util/sched (E2 Fix A) — **not** primary frag ratio alone |
| — | **NEW Fig 6** | Throughput under saturation (E2b + D1) |
| — | **NEW Fig 7** | Sensitivity heatmap (E5) |
| — | **NEW Fig 8** | Churn recovery (E6) ← `E6_recovery_curve` |

---

## 4. Tables — remove / replace

| Old | Fate | New |
|---|---|---|
| T1 cluster GPU dist | Keep (setup) | Table 1 may become baseline defs; cluster dist can stay as setup table |
| T2 workload | **Replace** with E7 | **Table 2** workload 0/1/2/4/8 (syn + OpenB) |
| T3 look-ahead rules | Keep in Design | Design table |
| T4 component comparison | Keep/revise | Design |
| **T5 default vs opt (63.2%)** | **REMOVE** | — |
| T6 related-work comparison | Rewrite without 63.2% | Discussion or drop bar claims |
| — | **NEW Table 1** | Baseline definitions |
| — | **NEW Table 3** | E1 multi-seed mean±std |
| — | **NEW Table 4** | E4 packing baselines |
| — | **NEW Table 5** | E3 ablation **+ D2 row** |
| — | **NEW Table 6** | E2 OpenB (ratio + stranded + sched %) |
| — | **NEW Table 7** | E2b + D1/D2 throughput/rejects |
| — | **NEW Table 8** | E10 + E2c/D3 per-pod latency |

---

## 5. Claims to delete (and why)

1. Unqualified **63.2%** fragmentation reduction — measured only vs LeastAllocated; packing baselines lower frag (E4); R4-C4.  
2. **8.6% lower latency** / “competitive latency” as a win — contradicted by E10/E2c (1.14–1.80×); R4-C5.  
3. **100% placement** as a general result — false on OpenB (81.07%); E2.  
4. **Viable drop-in for production** — no live cluster; R2-C5.  
5. **Power savings** from consolidation — R4-C9.  
6. **Network / hotspot failure resilience** as demonstrated — not modelled; R2-C3.  
7. Tier-matching as a **top-line** contribution that always helps — D2 no-op on OpenB; R7.  
8. Fig 5 / Table 6 juxtaposition of **63.2% vs FGD 49%** — different baselines; R4-C4.  
9. Total **wall-clock** latency in abstract/highlights — R8.

---

## 6. Limitations to add (Section 6)

1. Pure-Python simulation; no live cluster.  
2. Consolidation ≠ power without drain/power-down.  
3. No multi-tenant fairness / QoS isolation (ceiling ≠ ASTRAEA).  
4. No network-instability model.  
5. Lexicographic tie-break production hotspot risk (E9: no sim skew).  
6. Look-ahead ≥4 GPU threshold is heuristic (E6 2 vs 4).  
7. FGD/BFE = Python packing approximations.  
8. **NEW:** Intrinsic OpenB throughput loss 81.07% vs 88.22% (D1/D2).  
9. **NEW:** Per-pod scoring latency 1.14–1.80× default; sim-only.  
10. **NEW:** Tier-matching workload-dependent; OpenB no-op (D2).  
11. Frag ratio saturates when `empty_node_free=0`; use stranded-GPU (Fix A).  
(+ exclusive OpenB oversubscription / `gpu_milli` not modelled — fidelity note.)

---

## 7. New citations to add

- Fractional vs exclusive clarification (expand FGD positioning).  
- Two IoT–Edge–Cloud deterministic offloading papers (Reviewer #1).  
- HAMi, AdaGap, OEF (deeper engagement; R4-C11).  
- FGD & BFE cited as **evaluation baselines**, not only related work.

---

## 8. Deliverable format after approval (Step 2+)

1. Rewrite as Markdown (and/or LaTeX under `revision/manuscript/`) section-by-section with “Changed because:” notes.  
2. Regenerate Figs 2–8 from `results/processed/` + `plots/`.  
3. Final diff report (abstract side-by-side; number map; deleted claims; citations; figures).  
4. Patch response letter “Where in the manuscript” → new section numbers; R4-C2 includes D2 row.

**Out of scope until you approve:** editing the PDF/Word body, regenerating figures, changing response-letter section pointers.

---

## 9. Quality-gate checklist (post-rewrite)

- [ ] No unqualified “63.2%”  
- [ ] Abstract has 39.6% win + 81.07%/88.22% loss + 1.14–1.80× latency  
- [ ] Title is the consolidation-first trade-off title  
- [ ] Mean±std (5 seeds) in main results; seed-42 only in E3 ablation  
- [ ] Every comparison includes ≥1 packing baseline  
- [ ] Trade-off in abstract, intro, §5.4, conclusion  
- [ ] Intrinsic throughput loss in abstract, §5.6, Limitations  
- [ ] Tier = workload-dependent, not top-line C  
- [ ] No production / live / power / network-resilience / “lower latency” claims  
- [ ] Old Fig 5 gone; all figs regenerated  
- [ ] ≥11 limitation bullets  
- [ ] Every number → CSV row  

---

**STOP.** Please approve this plan (or mark edits) before Step 2 rewriting begins.
