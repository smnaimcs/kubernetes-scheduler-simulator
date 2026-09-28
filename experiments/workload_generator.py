import sys
import os
import random
import math
import csv
import json
from pathlib import Path

# Add local_lib to sys.path if present
local_lib = Path(__file__).resolve().parent.parent / "local_lib"
if local_lib.exists() and str(local_lib) not in sys.path:
    sys.path.insert(0, str(local_lib))

def generate_synthetic_workload(seed, num_pods=500, gpu_ratio=0.91):
    """
    Generate synthetic workload matching Table 2 of the manuscript:
    - 91% GPU-intensive pods (455 pods for 500 total)
    - 9% CPU-only pods (45 pods for 500 total)
    - Weighted GPU requests: 1, 1, 1, 2, 2, 4, 4, 8
    Returns list of pod dictionaries.
    """
    random.seed(seed)
    num_gpu_pods = int(round(num_pods * gpu_ratio))
    num_cpu_pods = num_pods - num_gpu_pods

    gpu_weights = [1, 1, 1, 2, 2, 4, 4, 8]
    pods = []

    # Generate GPU pods
    for i in range(num_gpu_pods):
        num_gpu = random.choice(gpu_weights)
        # realistic CPU & memory scaling per GPU pod
        cpu_milli = num_gpu * random.choice([4000, 8000, 16000])
        memory_mib = num_gpu * random.choice([16384, 32768, 65536])
        pods.append({
            "name": f"syn-gpu-pod-{i:04d}",
            "cpu_milli": cpu_milli,
            "memory_mib": memory_mib,
            "num_gpu": num_gpu,
            "gpu_milli": 1000,
            "gpu_spec": "",
            "qos": "Burstable",
            "pod_phase": "Running",
            "creation_time": i * 10,
            "deletion_time": 0,
            "scheduled_time": i * 10
        })

    # Generate CPU-only pods
    for i in range(num_cpu_pods):
        cpu_milli = random.choice([2000, 4000, 8000])
        memory_mib = random.choice([4096, 8192, 16384])
        pods.append({
            "name": f"syn-cpu-pod-{i:04d}",
            "cpu_milli": cpu_milli,
            "memory_mib": memory_mib,
            "num_gpu": 0,
            "gpu_milli": 0,
            "gpu_spec": "",
            "qos": "BE",
            "pod_phase": "Running",
            "creation_time": (num_gpu_pods + i) * 10,
            "deletion_time": 0,
            "scheduled_time": (num_gpu_pods + i) * 10
        })

    # Shuffle pods with the seed
    random.shuffle(pods)
    # Re-assign sequential names and timestamps after shuffle
    for idx, pod in enumerate(pods):
        pod["name"] = f"syn-pod-{idx:04d}"
        pod["creation_time"] = idx * 10
        pod["scheduled_time"] = idx * 10

    return pods

def load_alibaba_trace(path):
    """
    Parse Alibaba OpenB trace CSV file and return list of pod dictionaries.
    """
    pods = []
    with open(path, mode='r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader):
            creation_val = row.get("creation_time", "")
            deletion_val = row.get("deletion_time", "")
            sched_val = row.get("scheduled_time", "")
            pods.append({
                "name": row.get("name", f"openb-pod-{idx:04d}"),
                "cpu_milli": int(float(row.get("cpu_milli", 4000))),
                "memory_mib": int(float(row.get("memory_mib", 16384))),
                "num_gpu": int(float(row.get("num_gpu", 0))),
                "gpu_milli": int(float(row.get("gpu_milli", 1000))),
                "gpu_spec": row.get("gpu_spec", ""),
                "qos": row.get("qos", "Burstable"),
                "pod_phase": row.get("pod_phase", "Running"),
                "creation_time": float(creation_val) if creation_val and creation_val != "nan" else float(idx * 10),
                "deletion_time": float(deletion_val) if deletion_val and deletion_val != "nan" else 0.0,
                "scheduled_time": float(sched_val) if sched_val and sched_val != "nan" else float(idx * 10)
            })
    return pods

def generate_variable_arrival(seed, num_pods=500, pattern="poisson"):
    """
    Generate arrival timestamps according to pattern: poisson, bursty, or uniform.
    """
    random.seed(seed)
    pods = generate_synthetic_workload(seed, num_pods=num_pods)
    
    current_time = 0.0
    for idx, pod in enumerate(pods):
        if pattern == "uniform":
            inter_arrival = 10.0
        elif pattern == "poisson":
            # Lambda = 6 pods/min => 10s mean inter-arrival
            inter_arrival = random.expovariate(1.0 / 10.0)
        elif pattern == "bursty":
            # 80% arrive in bursts (1s interval), 20% spaced (50s interval)
            if random.random() < 0.8:
                inter_arrival = random.uniform(0.1, 2.0)
            else:
                inter_arrival = random.uniform(30.0, 60.0)
        else:
            inter_arrival = 10.0

        current_time += inter_arrival
        pod["creation_time"] = round(current_time, 2)
        pod["scheduled_time"] = round(current_time, 2)

    return pods

def save_workload_csv(pods, output_csv):
    """
    Save list of pod dicts to CSV file format suitable for pod_csv_to_yaml.py.
    """
    Path(output_csv).parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["name", "cpu_milli", "memory_mib", "num_gpu", "gpu_milli", 
                  "gpu_spec", "qos", "pod_phase", "creation_time", "deletion_time", "scheduled_time"]
    with open(output_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for p in pods:
            writer.writerow(p)

if __name__ == "__main__":
    workload = generate_synthetic_workload(seed=42, num_pods=500)
    print(f"Generated {len(workload)} pods for seed 42.")
    save_workload_csv(workload, "workloads/syn_seed42.csv")
