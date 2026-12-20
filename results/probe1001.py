import json, os, sys, threading, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
 os.environ[name]=str(ROOT/'results'/('probe1001_'+name.lower()))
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
print(post('9月15日装丁する'))
for q in ['9月15日装丁しますか','9月15日装丁する？','9月15日発注しますか']:
 print(q,repr(post(q)))
print(post('9月15日発注します'))
for q in ['9月15日発注しますか','9月15日発注する？']:
 print(q,repr(post(q)))
print(post('9月15日同人誌を印刷する'))
for q in ['9月15日同人誌を印刷しますか','9月15日同人誌を発注しますか']:
 print(q,repr(post(q)))
print(post('9月15日見積書を確認します'))
for q in ['9月15日見積書を確認しますか','9月15日見積書を確認する？']:
 print(q,repr(post(q)))
print('parse guards',srv.parse_future_yesno_plan_query('9月15日型紙を見直しますか'),srv.parse_future_yesno_plan_query('9月15日製図しますか'))
