## Observed

equivalence PASS (seed, policy, PASS):
(42, our_optimized, True), (42, ZeroScore, True), (42, NaiveBP, True), (42, default, True), (7, our_optimized, True), (7, ZeroScore, True), (7, NaiveBP, True), (7, default, True), (123, our_optimized, True), (123, ZeroScore, True), (123, NaiveBP, True), (123, default, True), (2024, our_optimized, True), (2024, ZeroScore, True), (2024, NaiveBP, True), (2024, default, True), (999, our_optimized, True), (999, ZeroScore, True), (999, NaiveBP, True), (999, default, True)

per-seed admitted / active (audit stdout):
42 our_optimized 486 / 208
42 ZeroScore 500 / 283
42 NaiveBP 500 / 344
42 default 471 / 451
7 our_optimized 489 / 199
7 ZeroScore 500 / 265
7 NaiveBP 500 / 333
7 default 469 / 456
123 our_optimized 494 / 216
123 ZeroScore 500 / 273
123 NaiveBP 500 / 336
123 default 474 / 455
2024 our_optimized 480 / 199
2024 ZeroScore 500 / 285
2024 NaiveBP 500 / 348
2024 default 459 / 447
999 our_optimized 495 / 208
999 ZeroScore 500 / 274
999 NaiveBP 500 / 343
999 default 482 / 465

admission % (pods_scheduled_pct, mean over seeds):
our_optimized 97.76
ZeroScore 100.0
NaiveBP 100.0
default 94.2

active nodes (mean over seeds):
our_optimized 206.0
ZeroScore 276.0
NaiveBP 340.8
default 454.8

stranded_free_gpus (mean over seeds):
our_optimized 145.2
ZeroScore 38.0
NaiveBP 27.0
default 2225.6

go_round_creates_tie (mean over seeds):
our_optimized 29.0
ZeroScore 0.0
NaiveBP 0.0
default 8.2

ceiling_changes_choice (our_optimized, mean): 340.4
la_changes_choice (our_optimized, mean): 4.2
tier_changes_choice (our_optimized, mean): 135.0

same_state_disagreement_rate_pct (seed, other):
42 ZeroScore 84.57
42 NaiveBP 92.39
42 default 79.84
7 ZeroScore 83.23
7 NaiveBP 92.02
7 default 84.87
123 ZeroScore 83.6
123 NaiveBP 90.89
123 default 83.2
2024 ZeroScore 84.79
2024 NaiveBP 92.5
2024 default 82.5
999 ZeroScore 85.66
999 NaiveBP 92.93
999 default 85.45

rejection classes:
('default', 'gpu_available_but_cpu_or_mem_blocked'): 145
('our_optimized', 'gpu_available_but_cpu_or_mem_blocked'): 56

## Not established

- per-seed pods_scheduled_pct, stranded_free_gpus, go_round_creates_tie, ceiling_changes_choice, la_changes_choice, tier_changes_choice (printed values for those fields are means)
- ceiling_changes_choice, la_changes_choice, tier_changes_choice for ZeroScore, NaiveBP, default (section 5 lists our_optimized only)
- any rejection class other than gpu_available_but_cpu_or_mem_blocked
- any admission_failures.csv rows for ZeroScore or NaiveBP
- what PASS compares (printed fields are seed, policy, True)
- variance, confidence intervals, or significance tests
- a Go scheduler result
- policy behavior beyond these source lines: scripts/E2b_throughput.py:25 ("default_kube", "default", None, "baseline"); scripts/E2b_throughput.py:65 SchedulerSimulator(nodes, policy=policy, config_params=config_params or {}); scripts/E2c_latency_normalized.py:22 ("default_kube", "default"); scripts/E2c_latency_normalized.py:36 SchedulerSimulator(nodes, policy=policy); scripts/E2_openb_replay.py:23 ("default_kube", "default"); scripts/E2_openb_replay.py:48 SchedulerSimulator(nodes, policy=policy)
- per-node GPU counts (column 5 label counts only): A10 2, G2 549, G3 39, model 1, P100 134, T4 404, V100M16 55, V100M32 30
