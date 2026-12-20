import sys, os, json
from pathlib import Path
ROOT = Path('/home/ubuntu/repos/cpu-llm')
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
    os.environ[name] = str(ROOT/'results'/('scan920_'+name.lower()))
sys.path.insert(0, str(ROOT))
import memory_server as srv
from http.server import ThreadingHTTPServer
import threading, urllib.request
server = ThreadingHTTPServer(('127.0.0.1', 0), srv.Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
port = server.server_address[1]
def post(text):
    body = json.dumps({'messages':[{'role':'user','content':text}]}).encode()
    req = urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions', data=body, headers={'Content-Type':'application/json'})
    return json.loads(urllib.request.urlopen(req, timeout=20).read())['choices'][0]['message']['content']
# integration round 2: correction compose stress — December evening scenario
convo = [
    '昨日2時間泳いでみた',
    'いや、3時間泳いだ',
    '泳ぎの経験は？',
    '母と計測館に行った',
    'いや、父と行った',
    '計測館の経験は？',
    'いや、水族館だった',
    '水族館の経験は？',
    '今日は疲れたから寝ない',
    '映画を3本見た',
    'いや、2本だった',
    '映画の経験は？',
]
for text in convo:
    r = post(text)
    print(f'{text!r}: {r[:40]!r}')
print('final:', {k: v for k, v in srv.experience_index.items() if not k.startswith('__')})
server.shutdown()
