import json, os, sys, threading, time, urllib.request, shutil
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path('.').resolve()
tmp = ROOT / 'results' / 'prod_e2e'
tmp.mkdir(exist_ok=True)
for f in tmp.glob('*'):
    f.unlink()
shutil.copy(ROOT / 'hermes_knowledge.json', tmp / 'knowledge.json')
os.environ['MEMORY_PATH'] = str(tmp / 'memory.pt')
os.environ['KNOWLEDGE_PATH'] = str(tmp / 'knowledge.json')
os.environ['IMPORTANCE_PATH'] = str(tmp / 'importance.json')
os.environ['EXPERIENCE_INDEX_PATH'] = str(tmp / 'index.json')
os.environ['EXPERIENCE_PATH'] = str(tmp / 'experience.jsonl')
sys.path.insert(0, str(ROOT))
import memory_server as srv

server = ThreadingHTTPServer(('127.0.0.1', 0), srv.Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
port = server.server_address[1]

def post(content, max_tokens=120):
    body = json.dumps({'messages':[{'role':'user','content':content}],'temperature':0.0,'max_tokens':max_tokens}, ensure_ascii=False).encode()
    req = urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions', data=body, headers={'Content-Type':'application/json'}, method='POST')
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=120) as r:
        out = json.loads(r.read().decode())['choices'][0]['message']['content']
    return out, time.perf_counter() - t0

rows = []
def check(name, content):
    text, lat = post(content)
    rows.append({'name':name,'input':content,'output':text[:80],'sec':round(lat,4)})
    print(name, round(lat,3), repr(text[:70]))

check('pikachu_query', 'ピカチュウとは？')
check('pikachu_query2', 'ピカチュウとは？')
check('wiki_query_nihongo', '日本語とは？')
srv.memory_state = None
check('cold_query', 'ヨーロッパとは？')
check('teach_fact', '好きなポケモンはピカチュウです')
check('query_new_fact', '好きなポケモンは？')
check('event_write', '昨日映画を見た')
check('event_query', '映画の経験は？')
check('unknown_query', '未知の惑星とは？')
server.shutdown(); server.server_close()
json.dump(rows, open(tmp/'prod_e2e.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('done')
