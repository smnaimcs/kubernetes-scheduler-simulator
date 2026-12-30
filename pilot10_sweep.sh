#!/bin/bash  
set -e  
WORKLOAD="openb_pod_list_default"  
TUNE=1.3  
SEED=42  
CEILINGS="0.70 0.75 0.80 0.85 0.90 0.95"  
PENALTIES="0.20 0.30 0.40 0.60 0.80"  
OUTROOT="experiments/sweep_tbp_pilot10"  
  
for CEIL in $CEILINGS; do  
  for PEN in $PENALTIES; do  
    EXPDIR="${OUTROOT}/${WORKLOAD}/TBP_ceil${CEIL}_pen${PEN}/${TUNE}/${SEED}"  
    mkdir -p "$EXPDIR" && touch "$EXPDIR/terminal.out"  
    python3 scripts/generate_config_and_run.py -d "$EXPDIR" -e -b -f "data/${WORKLOAD}" -TBP 1000 -tune "$TUNE" -tuneseed "$SEED" --shuffle-pod=true --tbp-util-ceiling "$CEIL" --tbp-ceiling-penalty "$PEN" -z "$EXPDIR/snapshot/ds01" | tee -a "$EXPDIR/terminal.out"  
    python3 scripts/analysis.py -f -g "$EXPDIR" | tee -a "$EXPDIR/terminal.out"  
  done  
done  
