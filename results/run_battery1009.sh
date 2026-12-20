#!/bin/bash
set -u
source evalenv.sh
rm -f results/battery1009_summary.txt
for spec in \
  correction:test_server_event_correction.py \
  count:test_server_event_count_correction.py \
  realworld:test_server_realworld_stress.py \
  crowding:test_server_crowding_stress.py \
  weekmonth:test_server_event_weekmonth.py \
  reliability:test_server_reliability.py \
  scaling:test_memory_scaling.py
do
  name=${spec%%:*}; file=${spec#*:}
  echo "== $name ==" | tee -a results/battery1009_summary.txt
  .venv/bin/python "$file" > "results/${name}1009.log" 2>&1
  echo "exit=$?" | tee -a results/battery1009_summary.txt
done
