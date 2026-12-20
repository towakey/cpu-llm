import json, os, sys, threading, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
 os.environ[name]=str(ROOT/'results'/('probe998edge_'+name.lower()))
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
post('明日実行する')
post('明日行きますか')
print('objectless unrelated execution =>',post('明日行きますか'))
post('明日陶芸房に行く')
print('objectless real movement =>',post('明日行きますか'))
print('wrong action =>',post('明日陶芸房に帰りますか'))
print('wrong object =>',post('明日骨董市に行きますか'))
print('nonmovement polite parse =>',srv.parse_future_yesno_plan_query('明日映画を見ますか'))
print('bare write parse =>',srv.parse_event_write('明日陶芸房に行きますか'))
