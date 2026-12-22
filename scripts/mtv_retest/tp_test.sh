#!/bin/bash
set -eu
v=$HOME/.cache/mtv_20261220
source "$v/bin/activate"
export PYTHONPATH="$v/tp"
d=logs/tool_tasks/20261221-retest
for x in input updated; do
 mkdir -p "$d/tp-$x"
 treeprofiler annotate -t data/case_study/human_cyp57/human_cyp57_bionj.nwk -m "$d/cyp57-$x.tsv" -o "$d/tp-$x" --input-type newick
done
treeprofiler plot --help > "$d/tp-plot-help.txt"

