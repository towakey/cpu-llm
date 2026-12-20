import json, os, sys, threading, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
 os.environ[name]=str(ROOT/'results'/('probe1012_'+name.lower()))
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
print('writepos',repr(post('昨日双子を連れて行ってきた')))
for q in ['昨日双子を連れて行ってきた？','双子を連れて行ってきた？','昨日双子を連れて行ってきましたか？','一昨日双子を連れて行ってきた？','昨日双子を連れて行った？','昨日双子を連れて行ってこなかった？']:
 print('qpos',q,repr(post(q)))
print('writeposp',repr(post('昨日園児を連れて行ってきました')))
for q in ['昨日園児を連れて行ってきましたか？','昨日園児を連れて行ってきた？','園児を連れて行ってきた？']:
 print('qposp',q,repr(post(q)))
print('writeneg',repr(post('昨日仔犬を連れて行ってこなかった')))
for q in ['昨日仔犬を連れて行ってこなかった？','仔犬を連れて行ってこなかった？','昨日仔犬を連れて行ってきませんでしたか？','一昨日仔犬を連れて行ってこなかった？','昨日仔犬を連れて行かなかった？','昨日仔犬を連れて行ってきた？']:
 print('qneg',q,repr(post(q)))
print('writenegp',repr(post('昨日迷子を連れて行ってきませんでした')))
for q in ['昨日迷子を連れて行ってきませんでしたか？','昨日迷子を連れて行ってこなかった？','迷子を連れて行ってこなかった？']:
 print('qnegp',q,repr(post(q)))
print('corr write',repr(post('昨日患者を連れて行ってこなかった')))
print('corr ack',repr(post('いや、連れて行ってきた')))
print('corr q',repr(post('昨日患者を連れて行ってきた？')))
print('state患者',srv.experience_index.get('患者'))
print('corrneg write',repr(post('昨日乳児を連れて行ってきた')))
print('corrneg ack',repr(post('いや、連れて行ってこなかった')))
print('corrneg q',repr(post('昨日乳児を連れて行ってこなかった？')))
print('state乳児',srv.experience_index.get('乳児'))
print('corrpol write',repr(post('昨日愛猫を連れて行ってきませんでした')))
print('corrpol ack',repr(post('いや、連れて行ってきました')))
print('corrpol q',repr(post('昨日愛猫を連れて行ってきましたか？')))
print('state愛猫',srv.experience_index.get('愛猫'))
print('keys',[k for k in srv.experience_index if not k.startswith('__') and any(x in str(srv.experience_index.get(k)) for x in ['連れて行って'])])
print('行きkey',[e for e in srv.experience_index.get('行き',[]) if '連れて行って' in e])
