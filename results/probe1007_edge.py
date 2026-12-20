import json, os, sys, threading, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
 os.environ[name]=str(ROOT/'results'/('probe1007edge_'+name.lower()))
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
print(post('明日白磁皿見に行く'))
print(post('明日黒釉皿を見に行ってきます'))
for q in ['明日白磁皿を見に行く？','明日白磁皿見に行く？','白磁皿を見に行く？','明日白磁皿を見る？','明日黒釉皿を見に行ってくる？','明日黒釉皿を見に行ってきますか？','明日黒釉皿を見に行く？','黒釉皿見に行ってくる？']:
 print(q,repr(post(q)))
print(post('昨日藍染反物見に行った'))
for q in ['昨日藍染反物を見に行った？','藍染反物見に行った？','昨日藍染反物を見た？']:
 print(q,repr(post(q)))
print('parsewrite',srv.parse_event_write('明日白磁皿見に行く'),srv.parse_event_write('明日お使いに行く'))
