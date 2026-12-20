import json, os, sys, threading, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
 os.environ[name]=str(ROOT/'results'/('probe1006edge_'+name.lower()))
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
print(post('昨日寝すぎた'))
print(post('昨日食べすぎた'))
print(post('昨日働きすぎた'))
print(post('昨日干し柿を食べすぎました'))
print(post('昨日焼き芋を焼きすぎた'))
for q in ['昨日寝た？','寝た？','昨日食べた？','食べた？','昨日働いた？','昨日干し柿を食べた？','干し柿食べた？','昨日焼き芋を焼いた？','昨日焼き芋を食べた？','昨日寝すぎた？']:
 print(q,repr(post(q)))
print('helper')
for x in ['飲みすぎた','食べすぎた','寝すぎた','働きすぎた','走りすぎた','やりすぎた','話しすぎた','残業しすぎた','使い過ぎました','見すぎた']:
 print(x,srv.excess_base_past_forms(x))
