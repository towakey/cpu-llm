import json, os, sys, threading, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
 os.environ[name]=str(ROOT/'results'/('probe1013k_'+name.lower()))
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
for c in ['昨日病人連れてきた','昨日病人連れた']:
 print('writepos',c,repr(post(c)),srv.experience_index.get('病人'))
for q in ['昨日病人連れてきた？','昨日病人連れた？','病人連れてきた？','昨日病人連れてきましたか？']:
 print('qpos',q,repr(post(q)))
print('corr write',repr(post('昨日老人連れてこなかった')))
print('corr ack',repr(post('いや、連れてきた')))
print('corr q',repr(post('昨日老人連れてきた？')),srv.experience_index.get('老人'))
print('corrpol write',repr(post('昨日幼猫連れてきませんでした')))
print('corrpol ack',repr(post('いや、連れてきました')))
print('corrpol q',repr(post('昨日幼猫連れてきましたか？')),srv.experience_index.get('幼猫'))
