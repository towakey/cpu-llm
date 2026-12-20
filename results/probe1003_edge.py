import json, os, sys, threading, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
 os.environ[name]=str(ROOT/'results'/('probe1003edge_'+name.lower()))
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
cases = [
 ('9月18日白樺皮を編む',['9月18日白樺皮を編む？','9月18日白樺皮を編みますか','9月18日白樺皮を編み直す？']),
 ('9月18日白樺皮を編みます',['9月18日白樺皮を編む？','9月18日白樺皮を編み直す？']),
 ('9月18日野草茶を比べます',['9月18日野草茶を比べる？']),
 ('9月18日金継工房に行く',['9月18日金継工房に行く？','9月18日金継工房に行ってくる？']),
 ('9月18日金継工房に行ってきます',['9月18日金継工房に行ってくる？','9月18日金継工房に行く？']),
 ('9月18日ミーティングをする',['9月18日ミーティングある？']),
]
for write,queries in cases:
 print('W',write,repr(post(write)))
 for q in queries: print(q,repr(post(q)))
