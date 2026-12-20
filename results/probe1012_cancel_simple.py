import json, os, sys, threading, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
 os.environ[name]=str(ROOT/'results'/('probe1012s_'+name.lower()))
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
def reset(obj):
 for e in list(srv.experience_index.get(obj,[])): srv.delete_experience_event(obj,e)
for obj,act in [('映画','見る'),('双子','連れて行ってくる')]:
 for form in ['のをやめた','のやめた','のはやめた']:
  reset(obj);post(f'明日{obj}を{act}')
  print('cancel',obj,form,repr(post(f'やっぱり明日{obj}を{act}{form}')),srv.experience_index.get(obj),repr(post(f'明日{obj}を{act}？')))
