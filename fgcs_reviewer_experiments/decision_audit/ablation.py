import sys, csv, collections as C
from pathlib import Path
from statistics import mean, pstdev
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from common import NODE_CSV_GPU, SEEDS_DEFAULT
from simulator import SchedulerSimulator, load_cluster_nodes
from workload_generator import generate_synthetic_workload

V = {"A_full": {}, "B_no_ceiling": {"ceiling_penalty": 1.0},
     "C_no_tier": {"disable_tier": True},
     "D_no_ceiling_no_tier": {"ceiling_penalty": 1.0, "disable_tier": True},
     "E_gpu_only_weights": {"w_gpu": 1.0, "w_cpu": 0.0, "w_mem": 0.0}}
nodes = load_cluster_nodes(NODE_CSV_GPU)
for name, cfg in V.items():
    acc = C.defaultdict(list)
    for seed in SEEDS_DEFAULT:
        pods = generate_synthetic_workload(seed=seed, num_pods=500)
        r = SchedulerSimulator(nodes, policy="our_optimized", config_params=cfg).run(pods)
        for k in ("pods_scheduled_pct", "active_nodes", "stranded_free_gpus", "frag_stranded_over_capacity"):
            acc[k].append(r[k])
    print(name, {k: (round(mean(v), 2), round(pstdev(v), 2)) for k, v in acc.items()})

rej = [r for r in csv.DictReader(open(ROOT / "decision_audit" / "admission_failures.csv")) if r["policy"] == "our_optimized"]
print("rejected", len(rej))
print("num_gpu", C.Counter(r["num_gpu"] for r in rej))
print("gpu_spec", C.Counter(r["gpu_spec"] for r in rej))
print("sum nodes_with_enough_gpu / cpu_blocked / mem_blocked",
      sum(int(r["nodes_with_enough_gpu"]) for r in rej), sum(int(r["of_those_cpu_blocked"]) for r in rej), sum(int(r["of_those_mem_blocked"]) for r in rej))
def static(r):
    return sum(1 for n in nodes if n.cpu_total >= float(r["cpu_milli"]) and n.memory_total >= float(r["memory_mib"]) and n.gpu_total >= int(r["num_gpu"]))
print("statically_capable_nodes", C.Counter(static(r) for r in rej))
print("cpu_milli", C.Counter(r["cpu_milli"] for r in rej))
print("memory_mib", C.Counter(r["memory_mib"] for r in rej))
