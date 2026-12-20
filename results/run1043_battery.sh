set -e
source evalenv.sh
.venv/bin/python test_server_event_correction.py > results/test1043_correction.log 2>&1
.venv/bin/python test_server_event_count_correction.py > results/test1043_count.log 2>&1
.venv/bin/python test_server_realworld_stress.py > results/test1043_realworld.log 2>&1
.venv/bin/python test_server_crowding_stress.py > results/test1043_crowding.log 2>&1
.venv/bin/python test_server_event_weekmonth.py > results/test1043_weekmonth.log 2>&1
.venv/bin/python test_server_reliability.py > results/test1043_reliability.log 2>&1
.venv/bin/python test_memory_scaling.py > results/test1043_scaling.log 2>&1
echo BATTERY_DONE
