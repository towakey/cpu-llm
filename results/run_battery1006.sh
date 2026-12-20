set -u
source evalenv.sh
PY=.venv/bin/python
run() {
  name="$1"; shift
  echo "=== $name start $(date -u +%H:%M:%S) ==="
  "$@" > "results/battery1006_${name}.log" 2>&1
  rc=$?
  echo "=== $name rc=$rc end $(date -u +%H:%M:%S) ==="
  [ "$rc" -eq 0 ] || exit "$rc"
}
run correction "$PY" test_server_event_correction.py
run count "$PY" test_server_event_count_correction.py
run realworld "$PY" test_server_realworld_stress.py
run crowding "$PY" test_server_crowding_stress.py
run weekmonth "$PY" test_server_event_weekmonth.py
run reliability "$PY" test_server_reliability.py
run scaling "$PY" test_memory_scaling.py
