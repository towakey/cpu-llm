import json, os, sys, threading, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
 os.environ[name]=str(ROOT/'results'/('probe1005_'+name.lower()))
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
for x in ['昨日麦茶を飲んだ','明日麦茶を飲んだ？','明日麦茶飲んだ？','昨日麦茶を飲んだ？']:
 print(x,repr(post(x)))
print(post('昨日収穫祭だった'))
for q in ['明日収穫祭あった？','明日収穫祭があった？','昨日収穫祭あった？']:
 print(q,repr(post(q)))
print(post('明日映画を見る予定'))
for q in ['昨日映画を見る？','昨日映画を見ますか？']:
 print(q,repr(post(q)))
print('parse exp 明日麦茶を飲んだ？', srv.parse_experience_casual_query('明日麦茶を飲んだ？'))
print('parse pos 明日麦茶を飲んだ？', srv.parse_positive_casual_event_query('明日麦茶を飲んだ？'))
