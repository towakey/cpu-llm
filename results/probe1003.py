import json, os, sys, threading, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
 os.environ[name]=str(ROOT/'results'/('probe1003_'+name.lower()))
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
print(post('9月17日琥珀板を彫り直します'))
for q in ['9月17日琥珀板を彫る？','9月17日琥珀板を彫り直す？']:
 print(q,repr(post(q)))
print(post('9月17日藍染布を編みます'))
for q in ['9月17日藍染布を編む？','9月17日藍染布を編み直す？']:
 print(q,repr(post(q)))
print(post('9月17日金継工房に行ってきます'))
for q in ['9月17日金継工房に行ってくる？','9月17日金継工房に行く？']:
 print(q,repr(post(q)))
