import sys, os, json
from pathlib import Path
ROOT = Path('/home/ubuntu/repos/cpu-llm')
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
    os.environ[name] = str(ROOT/'results'/('scan908_'+name.lower()))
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
    # heavy contraction casual register
    ('昨日泳いどいた', None),
    ('昨日泳いとった', None),
    ('昨日泳いちょった', None),
    ('昨日泳いとー', None),
    ('昨日泳いよった', None),
    # dialectal past/negative
    ('昨日泳がんかった', None),
    ('昨日泳いだっぺ', None),
    ('昨日泳いだべ', None),
    # emphasis/insistence shapes
    ('昨日泳いだもん', None),
    ('昨日泳いだもんね', None),
    # hearsay/report variants
    ('昨日泳いだそうよ', None),
    ('昨日泳ぐんだって', None),
    # nominalized casual
    ('昨日泳いだのよ', None),
    ('昨日泳いだのさ', None),
]
for text, _ in cases:
    srv.experience_index.clear()
    ack = post(text)
    st = state()
    print(f'{text!r}: ack={ack[:10]!r} keys={list(st.keys())} mem={list(st.values())[:1]}')
server.shutdown()
