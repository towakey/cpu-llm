import sys, os, json
from pathlib import Path
ROOT = Path('/home/ubuntu/repos/cpu-llm')
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
    os.environ[name] = str(ROOT/'results'/('scan911_'+name.lower()))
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
    # multiple events in one sentence (enumeration)
    ('昨日泳いだし走った', None),
    ('昨日泳いだり走ったりした', None),
    ('昨日泳いだあと走った', None),
    ('昨日泳ぐかわりに走った', None),
    # contrast/comparison
    ('昨日は泳いだが今日は走った', None),
    # reason+multi
    ('昨日疲れたから泳がなかった', None),
    # frequency+habit past
    ('昨日は3回泳いだ', None),
    ('先週は毎日泳いだ', None),
    # embedded time expressions
    ('昨日の午後泳いだ', None),
    ('昨日夕方泳いだ', None),
    # multiple adjuncts ordering variants
    ('昨日2時間母と泳いだ', None),
    ('母と2時間昨日泳いだ', None),
    ('昨日母と2時間泳いだ', None),
    ('2時間昨日母と泳いだ', None),
]
for text, _ in cases:
    srv.experience_index.clear()
    ack = post(text)
    st = state()
    print(f'{text!r}: ack={ack[:10]!r} keys={list(st.keys())} mem={list(st.values())[:1]}')
server.shutdown()
