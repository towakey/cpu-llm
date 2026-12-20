import sys, os, json
from pathlib import Path
ROOT = Path('/home/ubuntu/repos/cpu-llm')
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
    os.environ[name] = str(ROOT/'results'/('scan905_'+name.lower()))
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
    # X-合う mutual compound family
    ('昨日母と話し合った', None),
    ('昨日父と相談し合った', None),
    ('昨日家族で助け合った', None),
    ('昨日兄とけんかした', None),
    # bare 合う compounds without companion
    ('昨日話し合った', None),
    # other common compounds unverified
    ('昨日乗り換えた', None),
    ('昨日立ち寄った', None),
    ('昨日取り組んだ', None),
    ('昨日片付けた', None),
    ('昨日頑張った', None),
    ('昨日休憩した', None),
    ('昨日昼寝した', None),
    ('昨日夜更かしした', None),
    ('昨日早起きした', None),
]
for text, _ in cases:
    srv.experience_index.clear()
    ack = post(text)
    st = state()
    print(f'{text!r}: ack={ack[:10]!r} keys={list(st.keys())} mem={list(st.values())[:1]}')
server.shutdown()
