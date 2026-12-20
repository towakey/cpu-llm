import sys, os, json
from pathlib import Path
ROOT = Path('/home/ubuntu/repos/cpu-llm')
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
    os.environ[name] = str(ROOT/'results'/('scan919_'+name.lower()))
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
# natural multi-turn December conversation — compose validation
convo = [
    '昨日大掃除をした',
    '疲れた',
    '今日は午前に泳いでみた',
    'いや、午後だった',
    '泳ぎの経験は？',
    '明日初売りに行く予定',
    'やっぱり行かない',
    'ねえ昨日泳いだ？',
    '母と年賀状を書いた',
    'いや、父とだった',
    '年賀状の経験は？',
    '大掃除どうだった？',
]
for text in convo:
    r = post(text)
    print(f'{text!r}: {r[:38]!r}')
print('final state:', {k: v for k, v in srv.experience_index.items() if not k.startswith('__')})
server.shutdown()
