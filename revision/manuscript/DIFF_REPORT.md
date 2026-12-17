# Final Diff Report — Major Revision Rewrite

**Date:** 2026-09-30  
**New manuscript:** `revision/manuscript/MANUSCRIPT_REWRITE.md`  
**Figures:** `revision/manuscript/figures/Fig1–Fig8.{png,pdf}`  
**Plan:** `revision/MANUSCRIPT_CHANGE_PLAN.md`

---

## 1. Abstract side-by-side

### OLD (submitted)
> …reduces GPU fragmentation rate by **63.2%** (8.74% to 3.22%), consolidates the active footprint by **28.4%** (489 to 350 nodes), and lowers scheduling latency by **8.6%** (3,416.9 ms to 3,121.6 ms), while preserving a **100%** pod placement rate… suggesting it is a **viable drop-in replacement for production**…

### NEW (revision)
> …reduces the active-node footprint by **39.6%** relative to a naive bin-packing baseline at **2.92±0.50%** residual fragmentation, versus **0.55–1.72%** for pure packing policies… On OpenB… schedules **81.07%** of pods versus **88.22%** default and **85.11%** FGD, and per-pod scoring latency is **1.14–1.80×** the default… GPU-only weight variant schedules **79.42%**… tier-matching is a **no-op** on single-tier OpenB… **live-cluster validation remains future work.**

---

## 2. Every number that changed

| Location | OLD | NEW | Source |
|----------|-----|-----|--------|
| Title claim | “Mitigating GPU fragmentation…” | “…a consolidation-first trade-off study” | Plan §0 |
| Headline frag win | 63.2% (8.74→3.22 vs default) | **Deleted**; packing 0.55–1.72% vs proposed 2.92±0.50% | E4, E1 |
| Consolidation | 28.4% (489→350 vs default) | **39.6%** vs NaiveBP (340.8→206.0); also 54.7% vs default | E4, E1 |
| Latency | 8.6% **lower** wall (3416.9→3121.6) | **1.14×** OpenB / **1.80×** synth per-pod (sim-only) | E2c, E10 |
| Placement | 100% | OpenB **81.07%** vs 88.22% / 85.11% / 84.95% | E2 |
| Production | viable drop-in | plugin design; sim+OpenB; future live | R2-C5 |
| Active nodes (main) | 350 (seed 42) | **206.0±6.4** (5-seed) | E1 |
| Default frag (main) | 8.74% | **43.49±0.82%** (5-seed; always with packing) | E1 |
| Ablation full stack | — | 3.61% / 208 nodes (seed 42 only) | E3 |
| D1 | — | **79.42%** sched | E2b |
| D2 | — | identical 81.07% | E2b |
| Stranded (OpenB) | — | 339 / 35 / 48 / 16 | E2 Fix A |
| Churn restore | — | ~16 ms @ 10% | E6 |
| CPU fallback | — | 18.7%; factor 0.667 | E8 |

---

## 3. Claims deleted (and why)

1. Unqualified **63.2%** frag reduction — vs LeastAllocated only; packing wins on frag (E4); R4-C4.  
2. **8.6% lower latency** — contradicted by E10/E2c; R4-C5, R8.  
3. **100% placement** as general result — false on OpenB (E2).  
4. **Viable production drop-in** — no live cluster (R2-C5).  
5. **Power savings** from consolidation — R4-C9.  
6. Demonstrated **network-failure resilience** — not modelled (R2-C3).  
7. Tier-matching as unconditional top-line win — D2 no-op on OpenB (R7).  
8. Fig 5 / Table 6 **63.2% vs FGD 49%** bar — apples-to-oranges (R4-C4).  
9. Abstract **wall-clock** latency totals — R8.

---

## 4. New citations / related-work additions

- Explicit fractional vs exclusive allocation paragraph (positions FGD).  
- FGD & BFE cited as **evaluation packing baselines**.  
- HAMi, AdaGap, OEF (deepened).  
- Deterministic IoT–Edge–Cloud offloading papers (Reviewer #1).  
- ASTRAEA retained as fairness contrast (limitation: we do not provide QoS isolation).

---

## 5. Figures removed and replacements

| Removed | Replacement |
|---------|-------------|
| Old Fig 3 (default vs opt frag/nodes/latency) | Fig 3 E1 multi-seed; Fig 4 E4 baselines |
| Old Fig 4 util histograms (489/350) | Fig 2 E3 consolidation–frag scatter (headline) |
| **Old Fig 5 (63.2% related-work bar)** | **Removed permanently**; no replacement bar vs FGD 49% |
| — | Fig 1 architecture (redrawn; tier footnote) |
| — | Fig 5 OpenB stranded + throughput (Fix A) |
| — | Fig 6 E2b+D1 throughput |
| — | Fig 7 E5 sensitivity |
| — | Fig 8 E6 churn |

All regenerated under `revision/manuscript/figures/` via `scripts/regen_figures.py`.

---

## 6. New section map (for response letter)

| Topic | New location |
|-------|----------------|
| Fractional vs exclusive | §2.1 |
| Ceiling rationale | §3.2 |
| CPU overflow (E8) | §3.3, §5.10 |
| Tier workload-dependent | §3.4, §5.3 (D2), Limitations |
| Workload E7 | §4 Table 2 |
| Frag metric + Fix A | §4 |
| Multi-seed E1 | §5.1 Table 3 Fig 3 |
| Packing baselines E4 | §5.2 Table 4 Fig 4 |
| Ablation E3+D2 | §5.3 Table 5 |
| Trade-off | §5.4 Fig 2 |
| OpenB E2 | §5.5 Table 6 Fig 5 |
| Throughput D1/D2 | §5.6–5.7 Table 7 Fig 6 |
| Sensitivity E5 | §5.8 Fig 7 |
| Churn E6 | §5.9 Fig 8 |
| Determinism E9 | §5.11 |
| Latency E10/E2c | §5.12 Table 8 |
| Intrinsic throughput limitation | §6 + Abstract + §5.6 |

---

## 7. Quality gate

- [x] No unqualified “63.2%” in rewrite  
- [x] Abstract has 39.6% win + 81.07/88.22 loss + 1.14–1.80× latency  
- [x] Title is consolidation-first trade-off title  
- [x] Mean±std in main E1/E4 tables; seed-42 only in E3 ablation  
- [x] Comparisons include packing baselines  
- [x] Trade-off in abstract, intro, §5.4, conclusion  
- [x] Intrinsic throughput in abstract, §5.6, Limitations  
- [x] Tier workload-dependent  
- [x] No production / live / power / network-resilience / “lower latency” claims  
- [x] Old Fig 5 removed; Figs 1–8 regenerated  
- [x] Limitations cover required bullets  
- [x] Numbers map to CSV rows in `fgcs_reviewer_experiments/results/processed/`
