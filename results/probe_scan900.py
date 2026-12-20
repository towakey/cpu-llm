import sys, os, json
from pathlib import Path
ROOT = Path('/home/ubuntu/repos/cpu-llm')
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
    os.environ[name] = str(ROOT/'results'/('scan900_'+name.lower()))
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
    # directional compounds てくる/ていく
    ('昨日泳いできた', '泳ぎ'),
    ('昨日走ってきた', '走り'),
    ('昨日買ってきた', None),
    ('昨日遊んできた', '遊び'),
    # te-form aspect states
    ('昨日泳いでいた', '泳ぎ'),
    ('昨日本を読んでいた', '本'),
    # try-form
    ('昨日泳いでみた', '泳ぎ'),
    ('昨日走ってみた', '走り'),
    # finish/regret compounds
    ('昨日食べてしまった', '食べ'),
    ('昨日泳いじゃった', '泳ぎ'),
    # quotative report past
    ('昨日父が泳いだ', None),
    # humble/casual variants
    ('昨日泳いだよ', '泳ぎ'),
    ('昨日泳いだな', '泳ぎ'),
    ('昨日泳いだわ', '泳ぎ'),
    ('昨日泳いだぜ', '泳ぎ'),
    ('昨日泳いだの', '泳ぎ'),
]
for text, expect_key in cases:
    srv.experience_index.clear()
    ack = post(text)
    st = state()
    keys = list(st.keys())
    flag = ''
    if ack.startswith('はい'):
        if expect_key and keys != [expect_key]:
            flag = ' ** WRITE-ACK LYING?'
        elif not expect_key and keys:
            flag = ' ** unexpected write'
    print(f'{text!r}: ack={ack[:14]!r} keys={keys} mem={list(st.values())[:1]}{flag}')
server.shutdown()
