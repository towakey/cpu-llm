import sys, os, json
from pathlib import Path
ROOT = Path('/home/ubuntu/repos/cpu-llm')
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
    os.environ[name] = str(ROOT/'results'/('scan909_'+name.lower()))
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
    # unusual counters/measurement words
    ('昨日歩数計を1万歩歩いた', None),
    ('昨日1万歩歩いた', None),
    ('昨日5キロ走った', None),
    ('昨日5km走った', None),
    ('昨日30分泳いだ', None),
    ('昨日2セット泳いだ', None),
    ('昨日10ラウンド泳いだ', None),
    # ordinal/sequence shapes
    ('昨日3回目の泳ぎをした', None),
    ('昨日初めて泳いだ', None),
    ('昨日今年最後の泳ぎをした', None),
    # approximation
    ('昨日2時間ほど泳いだ', None),
    ('昨日2時間ばかり泳いだ', None),
    ('昨日2時間弱泳いだ', None),
    ('昨日2時間強泳いだ', None),
]
for text, _ in cases:
    srv.experience_index.clear()
    ack = post(text)
    st = state()
    print(f'{text!r}: ack={ack[:10]!r} keys={list(st.keys())} mem={list(st.values())[:1]}')
server.shutdown()
