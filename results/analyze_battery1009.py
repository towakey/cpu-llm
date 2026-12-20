import json, re
from pathlib import Path

def scan_bools(obj, path=''):
    if isinstance(obj, bool):
        return [(path, obj)]
    if isinstance(obj, dict):
        return [x for k,v in obj.items() for x in scan_bools(v, path+'.'+str(k) if path else str(k))]
    if isinstance(obj, list):
        return [x for i,v in enumerate(obj) for x in scan_bools(v, path+'['+str(i)+']')]
    return []

def final_json(log):
    for line in reversed(Path(log).read_text(errors='ignore').splitlines()):
        line=line.strip()
        if line.startswith('{'):
            try: return json.loads(line)
            except Exception: pass
    return {}

out={}
for name in ['correction','count']:
    d=final_json(f'results/{name}1009.log')
    bs=scan_bools(d)
    out[name]=(len(bs),sum(1 for _,v in bs if not v),[k for k,v in bs if not v][:20])
for name in ['realworld','crowding','scaling']:
    d=final_json(f'results/{name}1009.log')
    out[name]=d
text=Path('results/weekmonth1009.log').read_text(errors='ignore')
bools=re.findall(r'"([^"\n]+)": (true|false)',text)
out['weekmonth']=(len(bools),sum(v=='false' for _,v in bools),[k for k,v in bools if v=='false'][:20])
rel=Path('results/reliability1009.log').read_text(errors='ignore')
out['reliability']='ALL PASSED' in rel
print(json.dumps(out,ensure_ascii=False,indent=1))
