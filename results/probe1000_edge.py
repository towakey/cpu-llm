import json, os, sys, threading, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
 os.environ[name]=str(ROOT/'results'/('probe1000edge_'+name.lower()))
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
 req=urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions',data=body,headers={'Content-Type':'application/json'},method='POST')
 return json.loads(urllib.request.urlopen(req,timeout=20).read().decode())['choices'][0]['message']['content']
print(post('9月14日形見を思い出す'))
for q in ['9月14日出しますか','9月14日思い出しますか']:
 print(q,repr(post(q)))
print(post('9月14日版画紙を出す'))
for q in ['9月14日出しますか','9月14日版画紙を出しますか']:
 print(q,repr(post(q)))
print(post('9月14日羊毛布を作る'))
for q in ['9月14日作りますか','9月14日羊毛布を作りますか','9月14日岩塩を作りますか']:
 print(q,repr(post(q)))
