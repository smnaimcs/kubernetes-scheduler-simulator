# Decision-level audit of the proposed GPU scheduling policy

## 1. Scope and provenance
Seeds: [42, 7, 123, 2024, 999]; pods per workload: 500; policies: ['our_optimized', 'ZeroScore', 'NaiveBP', 'default']. Implementation audited:
`fgcs_reviewer_experiments/scripts/simulator.py`, class `SchedulerSimulator`, methods `score_node`, `place_one`, `run`
(the implementation used by `E1_multiseed.py` and `E4_baselines.py`). The Go plugin
`pkg/simulator/plugin/tier_bin_packing_score.go::calculateTierBinPackingScore` is not exercised by these scripts
and differs from the Python scorer (memory term with weights 0.50/0.30/0.20 vs. 0.625/0.375; CPU-only base `s_cpu` vs. `1-sCpu`;
ceiling over max(sGpu,sCpu,sMem) vs. max(sGpu,sCpu); float vs. integer-rounded scores). Conclusions apply to the Python simulator only.

Definition of the baseline. No policy named "zero-score" exists in `score_node`. `ZeroScore` here is a reconstruction: every feasible node scores 0.0, so `place_one` (`scored.sort(key=(score, sn), reverse=True)`) selects the feasible node with the lexicographically greatest `sn`. This must be confirmed against the reviewer's baseline.

## 2. Method
`AuditedSimulator` subclasses `SchedulerSimulator`; the original `place_one` performs selection and allocation. The wrapper
records pre-allocation state of every feasible node and the score components. Counterfactual rankings (ceiling, look-ahead, tier removed; Go-style integer rounding) are evaluated on the same state and are not executed.
Feasibility is the original `Node.can_fit` (CPU, memory, whole-GPU count).

Non-interference check (`equivalence_check.json`): PASS for all runs.

## 3. Observed outcomes (mean over seeds)
| policy | pods_scheduled_pct | gpu_pods_scheduled_pct | active_nodes | gpu_utilization | frag_partial_over_free | frag_stranded_over_capacity | stranded_free_gpus | total_free_gpus |
|---|---|---|---|---|---|---|---|---|
| our_optimized | 97.76 | 97.54 | 206.0 | 19.91 | 2.92 | 2.34 | 145.2 | 4975.2 |
| ZeroScore | 100.0 | 100.0 | 276.0 | 21.35 | 0.78 | 0.61 | 38.0 | 4885.6 |
| NaiveBP | 100.0 | 100.0 | 340.8 | 21.35 | 0.55 | 0.44 | 27.0 | 4885.6 |
| default | 94.2 | 93.63 | 454.8 | 17.62 | 43.49 | 35.83 | 2225.6 | 5117.6 |

## 4. Tie structure
| policy | float_tiebreak_decisions | mean_float_top_ties | go_round_creates_tie | go_round_choice_differs | mean_n_feasible |
|---|---|---|---|---|---|
| our_optimized | 230.8 | 89.36 | 29.0 | 21.6 | 904.2 |
| ZeroScore | 500.0 | 851.4 | 0.0 | 0.0 | 851.4 |
| NaiveBP | 385.4 | 213.99 | 0.0 | 0.0 | 835.66 |
| default | 457.6 | 312.18 | 8.2 | 55.0 | 980.92 |

## 5. Proposed policy components
| policy | ceil_any_decisions | ceil_cand_evals | ceil_changes_choice | la_active_decisions | la_changes_choice | tier_any_decisions | tier_changes_choice |
|---|---|---|---|---|---|---|---|
| our_optimized | 487.8 | 91434.8 | 340.4 | 160.6 | 4.2 | 277.6 | 135.0 |

## 6. Divergence from other policies
| seed | other | first_selection_divergence_i | first_admission_divergence_i | admitted_by_other_rejected_by_proposed | admitted_by_proposed_rejected_by_other | same_state_disagreement_rate_pct |
|---|---|---|---|---|---|---|
| 42 | ZeroScore | 0 | 310 | 14 | 0 | 84.57 |
| 42 | NaiveBP | 0 | 310 | 14 | 0 | 92.39 |
| 42 | default | 0 | 63 | 0 | 15 | 79.84 |
| 7 | ZeroScore | 0 | 340 | 11 | 0 | 83.23 |
| 7 | NaiveBP | 1 | 340 | 11 | 0 | 92.02 |
| 7 | default | 0 | 45 | 0 | 20 | 84.87 |
| 123 | ZeroScore | 0 | 308 | 6 | 0 | 83.6 |
| 123 | NaiveBP | 3 | 308 | 6 | 0 | 90.89 |
| 123 | default | 0 | 90 | 0 | 20 | 83.2 |
| 2024 | ZeroScore | 0 | 282 | 20 | 0 | 84.79 |
| 2024 | NaiveBP | 1 | 282 | 20 | 0 | 92.5 |
| 2024 | default | 0 | 42 | 0 | 21 | 82.5 |
| 999 | ZeroScore | 0 | 389 | 5 | 0 | 85.66 |
| 999 | NaiveBP | 0 | 389 | 5 | 0 | 92.93 |
| 999 | default | 0 | 50 | 0 | 13 | 85.45 |

## 7. Admission failures
| policy | class | rejections_over_all_seeds |
|---|---|---|
| default | gpu_available_but_cpu_or_mem_blocked | 145 |
| our_optimized | gpu_available_but_cpu_or_mem_blocked | 56 |

## 8. Interpretation
To be written from Sections 3-7 only.

## 9. Limitations
Python simulator only; synthetic workloads only; counterfactuals are single-step; ZeroScore is a reconstruction.

## 10. Reproduction
python3 decision_audit/audit_decisions.py
