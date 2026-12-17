#!/usr/bin/env python3
"""Workload synthesis and Alibaba OpenB trace loading."""
from __future__ import annotations

import csv
import random
from pathlib import Path


def generate_synthetic_workload(seed: int, num_pods: int = 500, gpu_ratio: float = 0.91):
    """
    Synthetic workload matching manuscript Table 2:
      - ~91% GPU-intensive, ~9% CPU-only
      - GPU request weights: 1,1,1,2,2,4,4,8
    """
    random.seed(seed)
    num_gpu_pods = int(round(num_pods * gpu_ratio))
    num_cpu_pods = num_pods - num_gpu_pods
    gpu_weights = [1, 1, 1, 2, 2, 4, 4, 8]
    pods = []

    for i in range(num_gpu_pods):
        num_gpu = random.choice(gpu_weights)
        cpu_milli = num_gpu * random.choice([4000, 8000, 16000])
        memory_mib = num_gpu * random.choice([16384, 32768, 65536])
        # Soft tier preference sampled from production mix
        gpu_spec = random.choice(["", "", "", "T4", "V100M16", "V100M32", "G3", "A10"])
        pods.append({
            "name": f"syn-gpu-pod-{i:04d}",
            "cpu_milli": cpu_milli,
            "memory_mib": memory_mib,
            "num_gpu": num_gpu,
            "gpu_milli": 1000,
            "gpu_spec": gpu_spec,
            "qos": "Burstable",
            "pod_phase": "Running",
            "creation_time": i * 10,
            "deletion_time": 0,
            "scheduled_time": i * 10,
        })

    for i in range(num_cpu_pods):
        pods.append({
            "name": f"syn-cpu-pod-{i:04d}",
            "cpu_milli": random.choice([2000, 4000, 8000]),
            "memory_mib": random.choice([4096, 8192, 16384]),
            "num_gpu": 0,
            "gpu_milli": 0,
            "gpu_spec": "",
            "qos": "BE",
            "pod_phase": "Running",
            "creation_time": (num_gpu_pods + i) * 10,
            "deletion_time": 0,
            "scheduled_time": (num_gpu_pods + i) * 10,
        })

    random.shuffle(pods)
    for idx, pod in enumerate(pods):
        pod["name"] = f"syn-pod-{idx:04d}"
        pod["creation_time"] = idx * 10
        pod["scheduled_time"] = idx * 10
    return pods


def generate_cpu_heavy_workload(seed: int, num_pods: int = 500, cpu_ratio: float = 0.70):
    """Workload dominated by CPU-only pods for E8 fallback stress."""
    random.seed(seed)
    num_cpu = int(round(num_pods * cpu_ratio))
    num_gpu = num_pods - num_cpu
    pods = []
    for i in range(num_cpu):
        pods.append({
            "name": f"cpu-heavy-{i:04d}",
            "cpu_milli": random.choice([8000, 16000, 32000, 48000]),
            "memory_mib": random.choice([16384, 32768, 65536]),
            "num_gpu": 0,
            "gpu_milli": 0,
            "gpu_spec": "",
            "qos": "BE",
            "pod_phase": "Running",
            "creation_time": i * 5,
            "deletion_time": 0,
            "scheduled_time": i * 5,
        })
    for i in range(num_gpu):
        g = random.choice([1, 2, 4])
        pods.append({
            "name": f"gpu-light-{i:04d}",
            "cpu_milli": g * 4000,
            "memory_mib": g * 16384,
            "num_gpu": g,
            "gpu_milli": 1000,
            "gpu_spec": "",
            "qos": "Burstable",
            "pod_phase": "Running",
            "creation_time": (num_cpu + i) * 5,
            "deletion_time": 0,
            "scheduled_time": (num_cpu + i) * 5,
        })
    random.shuffle(pods)
    for idx, pod in enumerate(pods):
        pod["name"] = f"cpuheavy-pod-{idx:04d}"
        pod["creation_time"] = idx * 5
        pod["scheduled_time"] = idx * 5
    return pods


def load_alibaba_trace(path, limit: int | None = None):
    pods = []
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader):
            if limit is not None and idx >= limit:
                break
            creation_val = row.get("creation_time", "")
            deletion_val = row.get("deletion_time", "")
            sched_val = row.get("scheduled_time", "")
            gpu_spec = row.get("gpu_spec", "") or ""
            if gpu_spec.lower() in ("nan", "none"):
                gpu_spec = ""
            pods.append({
                "name": row.get("name", f"openb-pod-{idx:04d}"),
                "cpu_milli": int(float(row.get("cpu_milli", 4000))),
                "memory_mib": int(float(row.get("memory_mib", 16384))),
                "num_gpu": int(float(row.get("num_gpu", 0))),
                "gpu_milli": int(float(row.get("gpu_milli", 1000))),
                "gpu_spec": gpu_spec,
                "qos": row.get("qos", "Burstable"),
                "pod_phase": row.get("pod_phase", "Running"),
                "creation_time": float(creation_val) if creation_val and creation_val != "nan" else float(idx * 10),
                "deletion_time": float(deletion_val) if deletion_val and deletion_val != "nan" else 0.0,
                "scheduled_time": float(sched_val) if sched_val and sched_val != "nan" else float(idx * 10),
            })
    return pods


def generate_variable_arrival(seed: int, num_pods: int = 500, pattern: str = "poisson"):
    random.seed(seed)
    pods = generate_synthetic_workload(seed, num_pods=num_pods)
    current_time = 0.0
    for pod in pods:
        if pattern == "uniform":
            inter_arrival = 10.0
        elif pattern == "poisson":
            inter_arrival = random.expovariate(1.0 / 10.0)
        elif pattern == "bursty":
            inter_arrival = random.uniform(0.1, 2.0) if random.random() < 0.8 else random.uniform(30.0, 60.0)
        else:
            inter_arrival = 10.0
        current_time += inter_arrival
        pod["creation_time"] = round(current_time, 2)
        pod["scheduled_time"] = round(current_time, 2)
    return pods


def save_workload_csv(pods, output_csv):
    Path(output_csv).parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "name", "cpu_milli", "memory_mib", "num_gpu", "gpu_milli",
        "gpu_spec", "qos", "pod_phase", "creation_time", "deletion_time", "scheduled_time",
    ]
    with open(output_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for p in pods:
            writer.writerow({k: p.get(k, "") for k in fieldnames})


def gpu_request_distribution(pods):
    counts = {"0": 0, "1": 0, "2": 0, "4": 0, "8": 0, "other": 0}
    for p in pods:
        g = int(p["num_gpu"])
        key = str(g) if str(g) in counts else "other"
        if key == "other" and g == 0:
            key = "0"
        counts[key] = counts.get(key, 0) + 1
    total = max(len(pods), 1)
    return [
        {"gpu_request": k, "count": v, "pct": round(100.0 * v / total, 2)}
        for k, v in counts.items()
    ]
