import sys, os, json
from pathlib import Path
ROOT = Path('/home/ubuntu/repos/cpu-llm')
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
    os.environ[name] = str(ROOT/'results'/('scan910_'+name.lower()))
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
# eval adjective write vein — positive eval after event is a major composition
cases = [
    '昨日の映画面白かった',
    '昨日の映画は面白かった',
    '映画面白かった',
    '昨日の泳ぎ楽しかった',
    '今日の会議長かった',
    '昨日のパン美味しかった',
    '昨日の試合すごかった',
    '昨日の散歩気持ちよかった',
    '昨日の仕事大変だった',
    '昨日の勉強難しかった',
]
for text in cases:
    srv.experience_index.clear()
    ack = post(text)
    st = state()
    print(f'{text!r}: ack={ack[:10]!r} keys={list(st.keys())} mem={list(st.values())[:1]}')
server.shutdown()
