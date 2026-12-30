
#!/usr/bin/env python3

import csv
import re
from pathlib import Path
from collections import defaultdict
from statistics import mean, stdev

ROOT = Path("experiments/sweep_tbp/openb_pod_list_default")
OUT = ROOT / "consolidated"
OUT.mkdir(parents=True, exist_ok=True)

FILES = [
    "analysis.csv",
    "analysis_frag.csv",
    "analysis_allo.csv",
]

def read_csv(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))

def normalize_columns(row):
    result = {}
    for key, value in row.items():
        # Remove the run-specific prefix from metric names.
        name = key.rsplit("-", 1)[-1] if "-" in key else key
        result[name] = value
    return result

def write_csv(path, rows):
    if not rows:
        print(f"No records: {path}")
        return

    fields = list(dict.fromkeys(
        key for row in rows for key in row
    ))

    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

runs = []
cdol_events = []
missing = []

for policy_dir in sorted(ROOT.glob("TBP_ceil*_pen*")):

    match = re.fullmatch(
        r"TBP_ceil([0-9.]+)_pen([0-9.]+)",
        policy_dir.name
    )

    if not match:
        continue

    ceiling, penalty = map(float, match.groups())

    for seed_dir in sorted(policy_dir.glob("*/[0-9]*")):

        if not seed_dir.is_dir():
            continue

        seed = int(seed_dir.name)

        record = {
            "ceiling": ceiling,
            "penalty": penalty,
            "seed": seed,
            "experiment_dir": str(seed_dir),
        }

        valid = True

        for filename in FILES:
            path = seed_dir / filename

            if not path.exists():
                missing.append({
                    **record,
                    "missing_file": filename
                })
                valid = False
                continue

            data = read_csv(path)

            if len(data) != 1:
                missing.append({
                    **record,
                    "missing_file": filename,
                    "problem": f"Expected 1 row, found {len(data)}"
                })
                valid = False
                continue

            record.update(normalize_columns(data[0]))

        if valid:
            runs.append(record)

        # Preserve consolidation event-level data separately.
        cdol_path = seed_dir / "analysis_cdol.csv"

        if cdol_path.exists():
            for event in read_csv(cdol_path):
                cdol_events.append({
                    "ceiling": ceiling,
                    "penalty": penalty,
                    "seed": seed,
                    **normalize_columns(event),
                })
        else:
            missing.append({
                **record,
                "missing_file": "analysis_cdol.csv"
            })

# Save individual run-level records.
write_csv(OUT / "sweep_runs.csv", runs)

# Save event-level records.
write_csv(OUT / "sweep_cdol_events.csv", cdol_events)

# Aggregate numerical metrics across seeds.
groups = defaultdict(list)

for row in runs:
    groups[(row["ceiling"], row["penalty"])].append(row)

summaries = []

metadata = {
    "ceiling", "penalty", "seed", "experiment_dir",
    "ow", "dr", "tn", "ts", "if", "ccmd",
    "policy", "de", "gs", "scmd"
}

for (ceiling, penalty), group in sorted(groups.items()):

    summary = {
        "ceiling": ceiling,
        "penalty": penalty,
        "n_runs": len(group),
    }

    keys = set().union(*(r.keys() for r in group))

    for key in sorted(keys - metadata):

        values = []

        for row in group:
            try:
                values.append(float(row[key]))
            except (ValueError, TypeError, KeyError):
                pass

        if not values:
            continue

        summary[f"{key}_mean"] = mean(values)
        summary[f"{key}_std"] = (
            stdev(values) if len(values) > 1 else 0
        )
        summary[f"{key}_min"] = min(values)
        summary[f"{key}_max"] = max(values)

    summaries.append(summary)

write_csv(OUT / "sweep_summary.csv", summaries)
write_csv(OUT / "sweep_missing.csv", missing)

print("\n========== SWEEP COLLECTION ==========")
print(f"Valid runs:       {len(runs)}")
print(f"CDOL events:      {len(cdol_events)}")
print(f"Missing/issues:   {len(missing)}")
print(f"Configurations:   {len(summaries)}")
print(f"Output directory: {OUT}")
print("======================================")
