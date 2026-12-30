#!/bin/bash  
set -e  
WORKLOAD="openb_pod_list_default"  
TUNE=1.3  
SEEDS="42 43"  
CELLS="0.85:0.40 1.00:0.40 0.85:1.00"  
  
for cell in $CELLS; do  
  CEIL="${cell%%:*}"  
  PEN="${cell##*:}"  
  for SEED in $SEEDS; do  
    EXPDIR="experiments/sweep_tbp/${WORKLOAD}/TBP_ceil${CEIL}_pen${PEN}/${TUNE}/${SEED}"  
    mkdir -p "$EXPDIR" && touch "$EXPDIR/terminal.out"  
    python3 scripts/generate_config_and_run.py -d "$EXPDIR" -e -b -f "data/${WORKLOAD}" -TBP 1000 -tune "$TUNE" -tuneseed "$SEED" --shuffle-pod=true --tbp-util-ceiling "$CEIL" --tbp-ceiling-penalty "$PEN" -z "$EXPDIR/snapshot/ds01" | tee -a "$EXPDIR/terminal.out"  
    python3 scripts/analysis.py -f -g "$EXPDIR" | tee -a "$EXPDIR/terminal.out"  
  done  
done  
