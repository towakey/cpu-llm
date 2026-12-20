import json, os, sys, threading, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
 os.environ[name]=str(ROOT/'results'/('probe1000_'+name.lower()))
 Path(os.environ[name]).unlink(missing_ok=True)
sys.path.insert(0,str(ROOT))
import memory_server as srv
server=ThreadingHTTPServer(('127.0.0.1',0),srv.Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
port=server.server_address[1]
def post(content):
 body=json.dumps({'messages':[{'role':'user','content':content}],'temperature':0.0,'max_tokens':120},ensure_ascii=False).encode()
 req=urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions',data=body,headers={'Content-Type':'application/json'},method='POST')
 return json.loads(urllib.request.urlopen(req,timeout=20).read().decode())['choices'][0]['message']['content']
print('simple',post('明日映画を見る'))
print(post('9月14日羊毛布を作る'))
for q in ['明日映画を見る？','9月14日羊毛布を作りますか','9月14日羊毛布を作る？','9月14日羊毛布を買いますか']:
 print(q,repr(post(q)))
print(post('9月14日岩塩を買います'))
for q in ['9月14日岩塩を買いますか','9月14日岩塩を買う？']:
 print(q,repr(post(q)))
print(post('9月14日走る'))
for q in ['9月14日走りますか','9月14日走る？','9月14日泳ぎますか']:
 print(q,repr(post(q)))
print(post('9月14日寝る'))
for q in ['9月14日寝ますか','9月14日起きますか']:
 print(q,repr(post(q)))
