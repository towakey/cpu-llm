import json, os, sys, threading, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
 os.environ[name]=str(ROOT/'results'/('probe1008cf_'+name.lower()))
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
print(post('昨日磨刀石見に行かなかった'))
print('corrpos',repr(post('いや、行った')))
print('qpos',repr(post('昨日磨刀石を見に行った？')))
print('qneg',repr(post('昨日磨刀石を見に行かなかった？')))
print(post('昨日金箔紙を見に行った'))
print('corrneg',repr(post('いや、行かなかった')))
print('qneg2',repr(post('昨日金箔紙を見に行かなかった？')))
print('qpos2',repr(post('昨日金箔紙を見に行った？')))
