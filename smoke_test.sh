#!/bin/bash  
set -e  
EXPDIR="experiments/smoke_test/ceil0.85_pen0.40/seed42"  
mkdir -p "$EXPDIR" && touch "$EXPDIR/terminal.out"  
python3 scripts/generate_config_and_run.py -d "$EXPDIR" -e -b -f data/openb_pod_list_default -TBP 1000 -tune 0.1 -tuneseed 42 --shuffle-pod=true --tbp-util-ceiling 0.85 --tbp-ceiling-penalty 0.40 -z "$EXPDIR/snapshot/ds01" | tee -a "$EXPDIR/terminal.out"  
python3 scripts/analysis.py -f -g "$EXPDIR" | tee -a "$EXPDIR/terminal.out"  
