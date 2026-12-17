#!/usr/bin/env python3
"""Decision-level audit of the Python SchedulerSimulator (fgcs_reviewer_experiments/scripts/simulator.py).

Read-only with respect to existing code/results: subclasses SchedulerSimulator, wraps score_node and
place_one, writes only under decision_audit/. Scheduling is delegated to the ORIGINAL place_one.

NOTE: 'ZeroScore' is NOT a policy in the repository. It is a reviewer-definition reconstruction
(constant score 0.0 for every feasible node, so place_one's (score, sn) descending sort reduces to
'highest sn wins').
"""
from __future__ import annotations
import argparse, csv, gzip, json, math, sys
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "scripts"))
from common import NODE_CSV_GPU, SEEDS_DEFAULT  # noqa: E402
import simulator as simmod  # noqa: E402
from simulator import SchedulerSimulator, load_cluster_nodes  # noqa: E402
from workload_generator import generate_synthetic_workload  # noqa: E402

PROPOSED_NAMES = ("V4", "our_optimized", "full_stack", "TierBinPacking", "d", "proposed")


class ZeroScoreSimulator(SchedulerSimulator):
    """Reference (uninstrumented) reconstruction of the reviewer's zero-score baseline."""
    def score_node(self, node, pod):
        return 0.0


def argmax_sn(items):
    return max(items, key=lambda x: (x[0], x[1]))[1]


def rnd100(x):
    return min(100, max(0, int(math.floor(x * 100 + 0.5))))


class AuditedSimulator(SchedulerSimulator):
    def __init__(self, nodes, policy, shadow_policies=(), full_cands=True, **kw):
        super().__init__(nodes, policy=policy, **kw)
        self._buf, self.trace, self._i = [], [], 0
        self.full_cands = full_cands
        self.is_proposed = policy in PROPOSED_NAMES
        self.shadow = {}
        for q in shadow_policies:
            if q != policy:
                self.shadow[q] = None if q == "ZeroScore" else SchedulerSimulator(nodes, policy=q)
        self.selfcheck_mismatch = 0

    def score_node(self, node, pod):
        s = 0.0 if self.policy == "ZeroScore" else super().score_node(node, pod)
        e = {"sn": node.sn, "cpu_free": node.cpu_free, "mem_free": node.memory_free,
             "gpu_free": node.gpu_free, "gpu_total": node.gpu_total, "model": node.model, "score": s}
        if self.is_proposed:
            e["comp"] = self._components(node, pod, s)
        e["alt"] = {q: (0.0 if sh is None else sh.score_node(node, pod)) for q, sh in self.shadow.items()}
        self._buf.append(e)
        return s

    def _components(self, node, pod, real):
        p = pod["num_gpu"]
        base, sg, sc, sm = self._base_pack(node, pod)
        mt = simmod.get_tier_multiplier(pod.get("gpu_spec", ""), node.model)
        tier_on = not self.disable_tier
        la_active = p >= self.lookahead_thresh
        r = node.gpu_free - p
        la = (1.15 if r == 0 else 1.10 if r % 4 == 0 else 0.90) if la_active else 1.0
        mx = max(sg, sc, sm)
        ceil = mx > self.ceiling
        def f(t, l, c):
            v = base
            if t and tier_on: v *= mt
            if l: v *= la
            if c and ceil: v *= self.ceiling_penalty
            return v
        full = f(True, True, True)
        if full != real:
            self.selfcheck_mismatch += 1
        return {"base": base, "tier_mult": mt if tier_on else 1.0, "la_factor": la, "la_active": la_active,
                "ceil": ceil, "ceil_dim": ("gpu" if mx == sg else "cpu" if mx == sc else "mem") if ceil else None,
                "s_no_tier": f(False, True, True), "s_no_la": f(True, False, True),
                "s_no_ceil": f(True, True, False)}

    def place_one(self, pod):
        i = self._i; self._i += 1
        self._buf = []
        node = super().place_one(pod)
        buf = self._buf
        rec = {"i": i, "pod": {"name": pod["name"], "cpu_milli": pod["cpu_milli"], "memory_mib": pod["memory_mib"],
                               "num_gpu": pod["num_gpu"], "gpu_spec": pod.get("gpu_spec", "")},
               "n_feasible": len(buf)}
        if node is None:
            rec["admitted"] = False
            rec["reject"] = self._classify_rejection(pod)
            rec["an"] = {}
        else:
            rec["admitted"] = True
            scores = [(e["score"], e["sn"]) for e in buf]
            top = max(s for s, _ in scores)
            tied = sorted(sn for s, sn in scores if s == top)
            sel = node.sn
            an = {"float_top_ties": len(tied), "tiebreak_used": len(tied) > 1,
                  "selected_is_max_sn_of_ties": sel == tied[-1],
                  "selected_equals_argmax": sel == argmax_sn(scores)}
            ints = [(rnd100(s), sn) for s, sn in scores]
            itop = max(s for s, _ in ints)
            an["go_round_top_ties"] = sum(1 for s, _ in ints if s == itop)
            an["go_round_choice_differs"] = argmax_sn(ints) != sel
            an["go_round_creates_tie"] = an["go_round_top_ties"] > 1 and len(tied) == 1
            if self.is_proposed:
                cs = [e["comp"] for e in buf]
                an["ceil_cands"] = sum(c["ceil"] for c in cs)
                an["ceil_any"] = an["ceil_cands"] > 0
                an["la_active"] = cs[0]["la_active"]
                an["tier_nonunit_cands"] = sum(c["tier_mult"] != 1.0 for c in cs)
                an["tier_any"] = an["tier_nonunit_cands"] > 0
                for k, nm in (("s_no_ceil", "ceil"), ("s_no_la", "la"), ("s_no_tier", "tier")):
                    alt = argmax_sn([(e["comp"][k], e["sn"]) for e in buf])
                    an[f"{nm}_changes_choice"] = alt != sel
            an["alt_choice"] = {q: argmax_sn([(e["alt"][q], e["sn"]) for e in buf]) for q in self.shadow}
            rec["tie"] = {"top_score": top, "tied_sn": tied}
            rec["selected"] = {"sn": sel, "gpu_free_after": node.gpu_free, "cpu_free_after": node.cpu_free,
                               "mem_free_after": node.memory_free}
            rec["an"] = an
            order = sorted(buf, key=lambda e: (e["score"], e["sn"]), reverse=True)
            keep = buf if self.full_cands else order[:10]
            rec["cands"] = [self._cand(e) for e in keep]
        self.trace.append(rec)
        return node

    @staticmethod
    def _cand(e):
        row = [e["sn"], e["cpu_free"], e["mem_free"], e["gpu_free"], e["gpu_total"], e["model"], e["score"]]
        c = e.get("comp")
        if c: row += [c["base"], c["tier_mult"], c["la_factor"], c["ceil"]]
        return row

    def _classify_rejection(self, pod):
        ns = [n for n in self.nodes if not n.failed]
        g = pod["num_gpu"]
        f_cpu = sum(pod["cpu_milli"] > n.cpu_free for n in ns)
        f_mem = sum(pod["memory_mib"] > n.memory_free for n in ns)
        f_gpu = sum(g > n.gpu_free for n in ns)
        tot = sum(n.gpu_free for n in ns); mx = max((n.gpu_free for n in ns), default=0)
        if g == 0:
            cls = "cpu_only_cpu_or_mem_exhausted"
            elig = []
        else:
            elig = [n for n in ns if n.gpu_free >= g]
            if tot < g: cls = "insufficient_total_free_gpu"
            elif not elig: cls = "free_gpus_fragmented_across_nodes"
            else: cls = "gpu_available_but_cpu_or_mem_blocked"
        return {"class": cls, "n_nodes": len(ns), "nodes_fail_cpu": f_cpu, "nodes_fail_mem": f_mem,
                "nodes_fail_gpu": f_gpu, "total_free_gpu": tot, "max_node_free_gpu": mx,
                "nodes_with_enough_gpu": len(elig),
                "of_those_cpu_blocked": sum(pod["cpu_milli"] > n.cpu_free for n in elig),
                "of_those_mem_blocked": sum(pod["memory_mib"] > n.memory_free for n in elig)}


def run_pair(nodes, pods, policy, shadows, full):
    if policy == "ZeroScore":
        ref = ZeroScoreSimulator(nodes, record_decisions=True)
    else:
        ref = SchedulerSimulator(nodes, policy=policy, record_decisions=True)
    r0 = ref.run(pods)
    aud = AuditedSimulator(nodes, policy, shadow_policies=shadows, full_cands=full, record_decisions=True)
    r1 = aud.run(pods)
    skip = {"scheduling_time_ms", "latency_p50_ms", "latency_p95_ms", "latency_p99_ms"}
    diffs = [k for k in r0 if k not in skip and r0[k] != r1[k]]
    eq = {"decisions_identical": ref.decisions == aud.decisions, "hash_ref": r0["decisions_hash"],
          "hash_audited": r1["decisions_hash"], "metric_diffs": diffs,
          "score_recompute_mismatches": aud.selfcheck_mismatch,
          "argmax_mismatches": sum(1 for r in aud.trace if r["admitted"] and not r["an"]["selected_equals_argmax"])}
    eq["PASS"] = eq["decisions_identical"] and not diffs and eq["argmax_mismatches"] == 0 and (
        not aud.is_proposed or eq["score_recompute_mismatches"] == 0)
    return r1, aud, eq


def summarize(seed, policy, res, trace):
    adm = [r for r in trace if r["admitted"]]
    A = [r["an"] for r in adm]
    row = {"seed": seed, "policy": policy, "n_pods": len(trace), "admitted": len(adm),
           "pods_scheduled_pct": round(res["pods_scheduled_pct"], 2),
           "gpu_pods_scheduled_pct": round(res["gpu_pods_scheduled_pct"], 2),
           "active_nodes": res["active_nodes"], "gpu_utilization": res["gpu_utilization"],
           "frag_partial_over_free": res["frag_partial_over_free"],
           "stranded_free_gpus": res["stranded_free_gpus"], "total_free_gpus": res["total_free_gpus"],
           "frag_stranded_over_capacity": res["frag_stranded_over_capacity"],
           "float_tiebreak_decisions": sum(a["tiebreak_used"] for a in A),
           "mean_float_top_ties": round(mean(a["float_top_ties"] for a in A), 2) if A else 0,
           "go_round_creates_tie": sum(a["go_round_creates_tie"] for a in A),
           "go_round_choice_differs": sum(a["go_round_choice_differs"] for a in A),
           "mean_n_feasible": round(mean(r["n_feasible"] for r in adm), 1) if adm else 0}
    if policy in PROPOSED_NAMES:
        for nm in ("ceil", "la", "tier"):
            row[f"{nm}_changes_choice"] = sum(a[f"{nm}_changes_choice"] for a in A)
        row["ceil_any_decisions"] = sum(a["ceil_any"] for a in A)
        row["ceil_cand_evals"] = sum(a["ceil_cands"] for a in A)
        row["la_active_decisions"] = sum(a["la_active"] for a in A)
        row["tier_any_decisions"] = sum(a["tier_any"] for a in A)
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="*", default=SEEDS_DEFAULT)
    ap.add_argument("--num-pods", type=int, default=500)
    ap.add_argument("--policies", nargs="*", default=["our_optimized", "ZeroScore", "NaiveBP", "default"])
    ap.add_argument("--no-full-cands", action="store_true", help="store top-10 candidates only")
    ap.add_argument("--out", default=str(HERE))
    a = ap.parse_args()
    out = Path(a.out); (out / "traces").mkdir(parents=True, exist_ok=True)
    nodes = load_cluster_nodes(NODE_CSV_GPU)
    summ, equiv, fails, div = [], [], [], []
    for seed in a.seeds:
        pods = generate_synthetic_workload(seed=seed, num_pods=a.num_pods)
        runs = {}
        for pol in a.policies:
            res, aud, eq = run_pair(nodes, pods, pol, a.policies, not a.no_full_cands)
            runs[pol] = aud.trace
            summ.append(summarize(seed, pol, res, aud.trace))
            equiv.append({"seed": seed, "policy": pol, **eq})
            with gzip.open(out / "traces" / f"trace_seed{seed}_{pol}.jsonl.gz", "wt") as f:
                for r in aud.trace: f.write(json.dumps(r) + "\n")
            for r in aud.trace:
                if not r["admitted"]:
                    fails.append({"seed": seed, "policy": pol, "i": r["i"], **r["pod"], **r["reject"]})
            print(f"seed={seed} {pol}: admitted={summ[-1]['admitted']} active={summ[-1]['active_nodes']} equiv={'PASS' if eq['PASS'] else 'FAIL'}")
        P = "our_optimized"
        if P in runs:
            for q in a.policies:
                if q == P: continue
                ta, tb = runs[P], runs[q]
                fs = next((x["i"] for x, y in zip(ta, tb) if x["admitted"] and y["admitted"] and x["selected"]["sn"] != y["selected"]["sn"]), None)
                fa = next((x["i"] for x, y in zip(ta, tb) if x["admitted"] != y["admitted"]), None)
                adm = [x for x in ta if x["admitted"]]
                div.append({"seed": seed, "proposed": P, "other": q,
                            "first_selection_divergence_i": fs, "first_admission_divergence_i": fa,
                            "admitted_by_other_rejected_by_proposed": sum(1 for x, y in zip(ta, tb) if y["admitted"] and not x["admitted"]),
                            "admitted_by_proposed_rejected_by_other": sum(1 for x, y in zip(ta, tb) if x["admitted"] and not y["admitted"]),
                            "same_state_disagreement_rate_pct": round(100 * sum(x["an"]["alt_choice"][q] != x["selected"]["sn"] for x in adm) / max(len(adm), 1), 2)})
    def wcsv(name, rows):
        if not rows: return
        keys = []
        for r in rows:
            for k in r:
                if k not in keys: keys.append(k)
        with (out / name).open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=keys, restval=""); w.writeheader(); w.writerows(rows)
    wcsv("per_seed_summary.csv", summ); wcsv("admission_failures.csv", fails)
    wcsv("divergence.csv", div)
    (out / "equivalence_check.json").write_text(json.dumps(equiv, indent=2))
    write_report(out, summ, fails, div, equiv, a)


def table(rows, cols):
    s = "| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n"
    for r in rows: s += "| " + " | ".join(str(r.get(c, "")) for c in cols) + " |\n"
    return s


def write_report(out, summ, fails, div, equiv, a):
    pols = a.policies
    def agg(rows, cols):
        res = []
        for p in pols:
            rs = [r for r in rows if r["policy"] == p]
            if rs: res.append({"policy": p, **{c: round(mean(float(r[c]) for r in rs if r.get(c, "") != ""), 2) for c in cols if any(r.get(c, "") != "" for r in rs)}})
        return res
    mcols = ["pods_scheduled_pct", "gpu_pods_scheduled_pct", "active_nodes", "gpu_utilization", "frag_partial_over_free", "frag_stranded_over_capacity", "stranded_free_gpus", "total_free_gpus"]
    tcols = ["float_tiebreak_decisions", "mean_float_top_ties", "go_round_creates_tie", "go_round_choice_differs", "mean_n_feasible"]
    pcols = ["ceil_any_decisions", "ceil_cand_evals", "ceil_changes_choice", "la_active_decisions", "la_changes_choice", "tier_any_decisions", "tier_changes_choice"]
    fcls = {}
    for f in fails: fcls[(f["policy"], f["class"])] = fcls.get((f["policy"], f["class"]), 0) + 1
    frows = [{"policy": p, "class": c, "rejections_over_all_seeds": n} for (p, c), n in sorted(fcls.items())]
    allpass = all(e["PASS"] for e in equiv)
    rep = f"""# Decision-level audit of the proposed GPU scheduling policy

## 1. Scope and provenance
Seeds: {a.seeds}; pods per workload: {a.num_pods}; policies: {pols}. Implementation audited:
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

Non-interference check (`equivalence_check.json`): {'PASS for all runs' if allpass else 'FAIL for at least one run - see file; results below are not valid until resolved'}.

## 3. Observed outcomes (mean over seeds)
{table(agg(summ, mcols), ["policy"] + mcols)}
## 4. Tie structure
{table(agg(summ, tcols), ["policy"] + tcols)}
## 5. Proposed policy components
{table(agg([r for r in summ if r["policy"] in PROPOSED_NAMES], pcols), ["policy"] + pcols)}
## 6. Divergence from other policies
{table(div, ["seed", "other", "first_selection_divergence_i", "first_admission_divergence_i", "admitted_by_other_rejected_by_proposed", "admitted_by_proposed_rejected_by_other", "same_state_disagreement_rate_pct"])}
## 7. Admission failures
{table(frows, ["policy", "class", "rejections_over_all_seeds"])}
## 8. Interpretation
To be written from Sections 3-7 only.

## 9. Limitations
Python simulator only; synthetic workloads only; counterfactuals are single-step; ZeroScore is a reconstruction.

## 10. Reproduction
python3 decision_audit/audit_decisions.py
"""
    (out / "decision_audit_report.md").write_text(rep)


if __name__ == "__main__":
    main()
