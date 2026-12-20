import json, os, sys, threading, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
 os.environ[name]=str(ROOT/'results'/('probe1012c_'+name.lower()))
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
print('writef',repr(post('明日双子を連れて行ってくる')))
for q in ['明日双子を連れて行ってくる？','明日双子を連れて行ってきますか？','双子を連れて行ってくる？','明後日双子を連れて行ってくる？','明日双子を連れて行く？']:
 print('qf',q,repr(post(q)))
print('writefp',repr(post('明日園児を連れて行ってきます')))
for q in ['明日園児を連れて行ってきますか？','明日園児を連れて行ってくる？','園児を連れて行ってくる？']:
 print('qfp',q,repr(post(q)))
print('state',srv.experience_index.get('双子'),srv.experience_index.get('園児'))
for c in ['やっぱり明日双子を連れて行ってくるのをやめた','明日双子を連れて行ってくるのをやめた','やっぱり明日双子を連れて行ってくるのやめた','明日双子を連れて行ってくるのはやめた']:
 print('canceltry',c,repr(post(c)),srv.experience_index.get('双子'))
print('cancelq',repr(post('明日双子を連れて行ってくる？')))
print('state2',srv.experience_index.get('双子'))
