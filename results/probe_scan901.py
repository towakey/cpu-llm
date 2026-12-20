import sys, os, json
from pathlib import Path
ROOT = Path('/home/ubuntu/repos/cpu-llm')
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
    os.environ[name] = str(ROOT/'results'/('scan901_'+name.lower()))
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
def state():
    return {k:v for k,v in srv.experience_index.items() if not k.startswith('__')}
cases = [
    ('昨日本を読んでみた', None),
    ('昨日映画を見てみた', None),
    ('昨日計測館に行ってみた', None),
    ('昨日パンを食べてみた', None),
    ('昨日泳いでみた', None),
    # negative/past-negative variants
    ('昨日泳いでみなかった', None),
    # query reach if write existed
    ('昨日走ってみた', None),
]
for text, _ in cases:
    srv.experience_index.clear()
    ack = post(text)
    st = state()
    print(f'{text!r}: ack={ack[:12]!r} keys={list(st.keys())} mem={list(st.values())[:1]}')
# frequency estimate: how would try-form compose with existing strips?
srv.experience_index.clear()
post('昨日泳いでみた')
print('q after failed write:', post('泳いだ？')[:30])
server.shutdown()
