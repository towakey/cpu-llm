import sys, os, json
from pathlib import Path
ROOT = Path('/home/ubuntu/repos/cpu-llm')
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
    os.environ[name] = str(ROOT/'results'/('scan904_'+name.lower()))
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
    # year-end season vein (current date dec 17)
    ('昨日大掃除をした', None),
    ('昨日忘年会に行った', None),
    ('昨日年賀状を書いた', None),
    ('昨日餅をついた', None),
    ('明日初売りに行く予定', None),
    ('昨日雪かきをした', None),
    # health vein
    ('昨日風邪をひいた', None),
    ('昨日頭痛がした', None),
    ('昨日病院で検査を受けた', None),
    # work vein
    ('昨日残業をした', None),
    ('昨日会議に出た', None),
    ('昨日上司と話し合った', None),
    # hobby/money vein
    ('昨日宝くじを買った', None),
    ('昨日株を買った', None),
    ('昨日フリマに出した', None),
]
for text, _ in cases:
    srv.experience_index.clear()
    ack = post(text)
    st = state()
    keys = list(st.keys())
    mem = list(st.values())[:1]
    flag = ''
    if ack.startswith('はい'):
        m0 = mem[0][0] if mem and mem[0] else ''
        # lying check: memory surface should be sensible echo of input
        if not m0 or 'をを' in m0 or m0.count('を') > 1:
            flag = ' ** CORRUPTION?'
    print(f'{text!r}: ack={ack[:10]!r} keys={keys} mem={mem}{flag}')
server.shutdown()
