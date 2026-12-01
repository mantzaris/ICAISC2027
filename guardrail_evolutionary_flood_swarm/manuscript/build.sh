#!/usr/bin/env bash
set -euo pipefail
# Run from repository root. Intermediate files remain inside this project.
project=guardrail_evolutionary_flood_swarm
mkdir -p "$project/work/paper"
python3 "$project/analysis/write_paper_evidence.py"
python3 "$project/manuscript/write_development_evidence.py"
python3 "$project/manuscript/write_local_episode_evidence.py"
python3 "$project/manuscript/write_mixed_pilot_evidence.py"
python3 "$project/manuscript/write_final_development_evidence.py"
python3 "$project/manuscript/write_continuation_evidence.py"
python3 "$project/manuscript/write_supplemental_evidence.py"
MPLCONFIGDIR="$PWD/$project/work/mpl" "$project/.venv/bin/python" "$project/analysis/plot_continuation_evidence.py"
python3 "$project/manuscript/verify_figure_evidence.py"
export TEXINPUTS="$PWD/$project/manuscript/template:${TEXINPUTS:-}"
for pass in 1 2; do
  pdflatex -halt-on-error -interaction=nonstopmode -output-directory="$project/work/paper" "$project/manuscript/main.tex" > "$project/work/paper/build-pass-$pass.txt"
done
cp "$project/work/paper/main.pdf" "$project/manuscript/draft.pdf"
pdfinfo "$project/manuscript/draft.pdf"
