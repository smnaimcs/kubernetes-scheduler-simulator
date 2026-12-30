#!/usr/bin/env bash

set -u

SWEEP_ROOT="experiments/sweep_tbp"
WORKLOAD="openb_pod_list_default"
TUNE="1.3"

SEEDS=(42 43 44 45 46 47 48 49 50 51)

for ceil in 0.75 0.80 0.85 0.90 0.95 1.00; do
    for pen in 0.20 0.40 0.60 0.80 1.00; do

        POLICY="TBP_ceil${ceil}_pen${pen}"

        for seed in "${SEEDS[@]}"; do

            EXPDIR="${SWEEP_ROOT}/${WORKLOAD}/${POLICY}/${TUNE}/${seed}"

            mkdir -p "${EXPDIR}/snapshot"
            touch "${EXPDIR}/terminal.out"

            echo "================================================"
            echo "Ceiling: ${ceil} | Penalty: ${pen} | Seed: ${seed}"
            echo "Directory: ${EXPDIR}"
            echo "================================================"

            if python3 scripts/generate_config_and_run.py \
                -d "${EXPDIR}" -e -b \
                -f "data/${WORKLOAD}" \
                -TBP 1000 \
                -tune "${TUNE}" \
                -tuneseed "${seed}" \
                --shuffle-pod=true \
                --tbp-util-ceiling "${ceil}" \
                --tbp-ceiling-penalty "${pen}" \
                -z "${EXPDIR}/snapshot/ds01" \
                2>&1 | tee -a "${EXPDIR}/terminal.out"
            then

                python3 scripts/analysis.py -f -g "${EXPDIR}" \
                    2>&1 | tee -a "${EXPDIR}/terminal.out"

            else
                echo "FAILED: ${POLICY}, seed ${seed}" \
                    | tee -a "${EXPDIR}/terminal.out"
            fi

        done
    done
done

echo "Parameter sweep completed."
