"""probe raw copy-cache capacity scaling with real wiki topics.

#154 result: 500 topics(19775 entries)exact 60/60 mean 9.6ms/query、cap20000到達(531 topics)で先頭20件が全滅しexact 40/60・latency10倍へ劣化。evictionはgracefulでなくwrong-answer contaminationを起こす。
"""
import json, os, sys, time
sys.path.insert(0,'.')
import torch
import probe_freeform_generation_cost as probe
import test_memory_scaling as ms
from ingest_wiki_facts import parse_topics

model = probe.model
stoi, itos = probe.stoi, probe.itos

limit = int(os.environ.get('WIKI_LIMIT','500'))
start = time.perf_counter()
state, snap80, write_elapsed = probe.write_wiki_state(limit)
entries = int(state[0][1][0].size(1))
print('write_elapsed', round(write_elapsed,2), 'entries', entries)

topics = list(parse_topics(limit).keys())
sample = topics[:20] + topics[len(topics)//2-10:len(topics)//2+10] + topics[-20:]
exact = 0
lat = []
fails = []
for topic in sample:
    value = "と".join(parse_topics(limit)[topic])
    t0 = time.perf_counter()
    text = ms.generate(model, stoi, itos, f"好きな{topic}は？", state, max_tokens=120)
    lat.append(time.perf_counter()-t0)
    ok = text.strip() == value + "です。"
    exact += ok
    if not ok and len(fails)<5:
        fails.append((topic, text.strip()[:60], (value+"です。")[:60]))
print('exact', exact, '/', len(sample))
print('query_sec_mean', round(sum(lat)/len(lat),4), 'max', round(max(lat),4))
print('fails', fails)
json.dump({'limit':limit,'write_elapsed':write_elapsed,'entries':entries,'exact':exact,'total':len(sample),'query_sec_mean':sum(lat)/len(lat),'fails':fails}, open('results/wiki500_scaling_probe.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)
