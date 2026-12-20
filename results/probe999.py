import json, os, sys, threading, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
 os.environ[name]=str(ROOT/'results'/('probe999_'+name.lower()))
 Path(os.environ[name]).unlink(missing_ok=True)
sys.path.insert(0,str(ROOT))
import memory_server as srv
server=ThreadingHTTPServer(('127.0.0.1',0),srv.Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
port=server.server_address[1]
def post(content):
 body=json.dumps({'messages':[{'role':'user','content':content}],'temperature':0.0,'max_tokens':120},ensure_ascii=False).encode()
 req=urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions',data=body,headers={'Content-Type':'application/json'},method='POST')
 try:
  return json.loads(urllib.request.urlopen(req,timeout=20).read().decode())['choices'][0]['message']['content']
 except urllib.error.HTTPError as e:
  return 'HTTP'+str(e.code)+':'+e.read().decode()
for write,queries in [
 ('昨日映画を見なかった',['映画を見ませんでしたか','映画を見ませんでしたか？','映画を見ませんでした？','昨日映画を見ませんでしたか','昨日映画を見ませんでした？','映画を見なかった？']),
 ('昨日演劇を見ませんでした',['演劇を見ませんでしたか？','演劇を見なかった？']),
]:
 print('WRITE',write,'=>',post(write))
 print('index',srv.experience_index)
 for q in queries:
  print('QUERY',q,'parse',srv.parse_negative_casual_event_query(q),'=>',post(q))
 srv.experience_index.clear()
