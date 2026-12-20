import sys, os, json
from pathlib import Path
ROOT = Path('/home/ubuntu/repos/cpu-llm')
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
    os.environ[name] = str(ROOT/'results'/('scan903_'+name.lower()))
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
    # てしまった variants beyond scan900
    ('昨日忘れてしまった', None),
    ('昨日なくしてしまった', None),
    ('昨日壊してしまった', None),
    # ちゃう contraction negative/future
    ('昨日泳いじゃいました', '泳ぎ'),
    # causative/passive report
    ('昨日父に泳がされた', None),
    ('昨日父に怒られた', None),
    # potential past report
    ('昨日泳げた', '泳ぎ'),
    ('昨日走れた', '走り'),
    # hearsay endings (pinned reject family?)
    ('昨日泳いだって', None),
    ('昨日泳いだらしい', None),
    # emphatic のだ past
    ('昨日泳いだんだ', '泳ぎ'),
    ('昨日泳いだんです', '泳ぎ'),
    # nominalized report
    ('昨日泳いだの', '泳ぎ'),
]
for text, expect_key in cases:
    srv.experience_index.clear()
    ack = post(text)
    st = state()
    keys = list(st.keys())
    flag = ''
    if ack.startswith('はい') and expect_key and keys != [expect_key]:
        flag = ' ** CHECK'
    print(f'{text!r}: ack={ack[:12]!r} keys={keys} mem={list(st.values())[:1]}{flag}')
server.shutdown()
