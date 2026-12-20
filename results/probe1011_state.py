import json, os, sys, threading, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
 os.environ[name]=str(ROOT/'results'/('probe1008_'+name.lower()))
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
print('write',repr(post('昨日盲導犬を連れて行かなかった')))
for q in ['昨日盲導犬を連れて行かなかった？','盲導犬を連れて行かなかった？','昨日盲導犬を連れて行きませんでしたか？','一昨日盲導犬を連れて行かなかった？','昨日盲導犬を連れなかった？','昨日盲導犬を連れて行った？']:
 print('q',q,repr(post(q)))
print('writep',repr(post('昨日保護猫を連れて行きませんでした')))
for q in ['昨日保護猫を連れて行きませんでしたか？','昨日保護猫を連れて行かなかった？','保護猫を連れて行かなかった？']:
 print('qp',q,repr(post(q)))
print('writekuru',repr(post('昨日飼い犬を連れてこなかった')))
for q in ['昨日飼い犬を連れてこなかった？','昨日飼い犬を連れてきませんでしたか？','飼い犬を連れてこなかった？']:
 print('qk',q,repr(post(q)))
print('corr write',repr(post('昨日甥を連れて行かなかった')))
print('corr ack',repr(post('いや、連れて行った')))
print('corr q',repr(post('昨日甥を連れて行った？')))
print('state甥',srv.experience_index.get('甥'))
print('corrneg write',repr(post('昨日姪を連れて行った')))
print('corrneg ack',repr(post('いや、連れて行かなかった')))
print('corrneg q',repr(post('昨日姪を連れて行かなかった？')))
print('state姪',srv.experience_index.get('姪'))
print('corrpol write',repr(post('昨日老犬を連れて行きませんでした')))
print('corrpol ack',repr(post('いや、連れて行きました')))
print('corrpol q',repr(post('昨日老犬を連れて行きましたか？')))
print('state老犬',srv.experience_index.get('老犬'))
print('keys',[k for k in srv.experience_index if not k.startswith('__') and ('連れ' in str(srv.experience_index.get(k)) or k in ('盲導犬','保護猫','飼い犬','連れ'))])
print('盲',srv.experience_index.get('盲導犬'))
print('保',srv.experience_index.get('保護猫'))
print('飼',srv.experience_index.get('飼い犬'))
print('連',srv.experience_index.get('連れ'))
