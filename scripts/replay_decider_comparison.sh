#!/usr/bin/env bash
# Run with the project dependencies installed and python on PATH.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
production=612c0ae44dee9b2496c6ea115d8ff7be387fbaa5
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
git archive "$production" | tar -x -C "$scratch"
cp scripts/{compare_deciders,record_decisions,score_decisions}.py "$scratch/scripts/"
results=docs/research/decider-comparison
mkdir -p "$scratch/$results"
cp -R "$results/." "$scratch/$results/"
(
    cd "$scratch"
    export PYTHONPATH="$scratch/src:$scratch"
    export BRAINLINT_OFFLINE=1
    python -m scripts.compare_deciders > "$results/code.csv"
    python -m scripts.score_decisions
    python -m scripts.score_decisions --expanded
)
for table in code scores thresholds traffic expanded-scores expanded-thresholds expanded-traffic; do
    cmp "$results/$table.csv" "$scratch/$results/$table.csv"
done
echo "All seven tables reproduced byte for byte."
