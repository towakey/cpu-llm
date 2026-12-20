import sys, os, json
from pathlib import Path
ROOT = Path('/home/ubuntu/repos/cpu-llm')
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
    os.environ[name] = str(ROOT/'results'/('scan906_'+name.lower()))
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
# query-side scan: colloquial confirmation shapes against existing memory
post('昨日映画を見た')
cases = [
    '昨日映画見た？',
    '映画見たっけ？',
    '映画見たか？',
    '映画見たよね？',
    '映画見たでしょ？',
    '映画見たじゃん？',
    '映画見たの？',
    '映画見た？',
    '見たっけ？',
    '映画って見た？',
    '映画は見た？',
    '昨日さ、映画見た？',
    'ねえ映画見た？',
    'あのさ映画見た？',
]
for q in cases:
    r = post(q)
    deny = '覚えていません' in r or 'すみません' in r
    print(f'{q!r}: {"DENY **" if deny else "ok"} {r[:30]!r}')
server.shutdown()
