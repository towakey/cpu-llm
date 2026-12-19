#!/bin/bash
cd /home/ubuntu/repos/cpu-llm
source evalenv.sh
.venv/bin/python test_server_event_memory.py > results/test1211_event.log 2>&1
python3 -c "
import json
d=json.load(open('results/server_event_memory.json'))
bools=[k for k,v in d.items() if v is False]
print('bools',len(d),'false',len(bools),bools[:12])
print('g1209:',d.get('game1209_duration_count_double_ok'),'g1210:',d.get('game1210_relative_inversion_guard_ok'),'g1211:',d.get('game1211_te_manner_movement_ok'),'g1212:',d.get('game1212_tsuide_fusion_guard_ok'))
"
for t in test_server_event_correction test_server_event_count_correction test_server_realworld_stress test_server_crowding_stress test_server_event_weekmonth test_server_reliability test_memory_scaling; do
  timeout 900 .venv/bin/python $t.py > results/test1211_$t.log 2>&1
done
python3 -c "
import json
for f in ['results/server_event_correction.json','results/server_event_count_correction.json','results/server_event_weekmonth.json','results/memory_scaling_tokenkey2.json']:
    d=json.load(open(f))
    bad=[k for k,v in d.items() if v is False and not (f.endswith('tokenkey2.json') and k=='query_update')]
    print(f.split('/')[-1],'badbool',len(bad),bad[:4])
for name in ['test_server_realworld_stress','test_server_crowding_stress']:
    lines=[l for l in open(f'results/test1211_{name}.log') if l.strip().startswith('{')]
    d=json.loads(lines[-1])
    ex=sum(v.get('exact',0) for v in d.values() if isinstance(v,dict))
    tot=sum(v.get('total',0) for v in d.values() if isinstance(v,dict))
    print(name,ex,'of',tot)
lines=[l for l in open('results/test1211_test_memory_scaling.log') if l.strip().startswith('{')]
d=json.loads(lines[-1])
print('scaling',d.get('exact'),'of',d.get('total'))
print('reliability','ALL PASSED' in open('results/test1211_test_server_reliability.log').read())
"
echo BATTERY10B_DONE
