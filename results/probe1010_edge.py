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
for x in ['昨日北坑道に入ってこなかった','昨日北坑道に入ってきませんでした']:
 print('write',x,repr(post(x)))
for q in ['昨日北坑道に入ってこなかった？','北坑道に入ってこなかった？','昨日北坑道に入ってきませんでしたか？','一昨日北坑道に入ってこなかった？','昨日北坑道に入らなかった？','昨日北坑道に入った？','昨日北坑道に入ってきた？']:
 print('q',q,repr(post(q)))
print('write2',repr(post('昨日山荘に帰ってきませんでした')))
for q in ['昨日山荘に帰ってきませんでしたか？','昨日山荘に帰ってこなかった？','山荘に帰ってこなかった？']:
 print('q2',q,repr(post(q)))
print('write3',repr(post('昨日地下倉庫から出てこなかった')))
for q in ['昨日地下倉庫から出てこなかった？','昨日地下倉庫から出てきませんでしたか？','昨日地下倉庫から出なかった？']:
 print('q3',q,repr(post(q)))
print('corr write',repr(post('昨日西坑道に入ってこなかった')))
print('corr ack',repr(post('いや、入った')))
print('corr q',repr(post('昨日西坑道に入った？')))
print('state西',srv.experience_index.get('西坑道'))
print('corrfull write',repr(post('昨日東坑道に入ってきませんでした')))
print('corrfull ack',repr(post('いや、入ってきました')))
print('corrfull q',repr(post('昨日東坑道に入ってきましたか？')))
print('state東',srv.experience_index.get('東坑道'))
print('corrneg write',repr(post('昨日湖畔荘に帰ってきた')))
print('corrneg ack',repr(post('いや、帰ってこなかった')))
print('corrneg q',repr(post('昨日湖畔荘に帰ってこなかった？')))
print('state湖',srv.experience_index.get('湖畔荘'))
print('corrnegfull write',repr(post('昨日地下書庫から出てきました')))
print('corrnegfull ack',repr(post('いや、出てきませんでした')))
print('corrnegfull q',repr(post('昨日地下書庫から出てきませんでしたか？')))
print('state書',srv.experience_index.get('地下書庫'))
for q in ['昨日地下倉庫に出てこなかった？','昨日北坑道から入ってこなかった？','昨日山荘に帰らなかった？','昨日山荘に帰った？']:
 print('edge',q,repr(post(q)))
