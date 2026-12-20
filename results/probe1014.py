import json, os, sys, threading, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
 os.environ[name]=str(ROOT/'results'/('probe1014_'+name.lower()))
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
scenarios=[
 ('雨傘','持って行った',['昨日雨傘持って行った？','雨傘持って行った？','昨日雨傘持って行きましたか？','一昨日雨傘持って行った？','昨日雨傘持って行かなかった？']),
 ('折り畳み傘','持って行きました',['昨日折り畳み傘持って行きましたか？','昨日折り畳み傘持って行った？','折り畳み傘持って行った？']),
 ('水筒','持って行かなかった',['昨日水筒持って行かなかった？','水筒持って行かなかった？','昨日水筒持って行きませんでしたか？','一昨日水筒持って行かなかった？','昨日水筒持たなかった？','昨日水筒持って行った？']),
 ('弁当箱','持って行きませんでした',['昨日弁当箱持って行きませんでしたか？','昨日弁当箱持って行かなかった？','弁当箱持って行かなかった？']),
 ('工具箱','持ってきた',['昨日工具箱持ってきた？','昨日工具箱持った？','工具箱持ってきた？','昨日工具箱持ってきましたか？']),
 ('救急箱','持ってこなかった',['昨日救急箱持ってこなかった？','救急箱持ってこなかった？','昨日救急箱持ってきませんでしたか？','昨日救急箱持たなかった？']),
 ('懐中電灯','持って行ってきた',['昨日懐中電灯持って行ってきた？','懐中電灯持って行ってきた？','昨日懐中電灯持って行ってきましたか？','昨日懐中電灯持って行った？']),
 ('携帯扇風機','持って行ってこなかった',['昨日携帯扇風機持って行ってこなかった？','携帯扇風機持って行ってこなかった？','昨日携帯扇風機持って行ってきませんでしたか？','昨日携帯扇風機持って行かなかった？']),
 ('保温瓶','持ちませんでした',['昨日保温瓶持ちませんでしたか？','昨日保温瓶持たなかった？','保温瓶持たなかった？']),
]
for obj,act,qs in scenarios:
 print('write',obj,act,repr(post('昨日'+obj+act)))
 for q in qs: print('q',obj,q,repr(post(q)))
print('corr write',repr(post('昨日防災袋持って行かなかった')))
print('corr ack',repr(post('いや、持って行った')))
print('corr q',repr(post('昨日防災袋持って行った？')),srv.experience_index.get('防災袋'))
print('corrneg write',repr(post('昨日非常食持って行ってきた')))
print('corrneg ack',repr(post('いや、持って行ってこなかった')))
print('corrneg q',repr(post('昨日非常食持って行ってこなかった？')),srv.experience_index.get('非常食'))
print('corrku write',repr(post('昨日お守り持ってこなかった')))
print('corrku ack',repr(post('いや、持ってきた')))
print('corrku q',repr(post('昨日お守り持ってきた？')),srv.experience_index.get('お守り'))
print('行きkey',[e for e in srv.experience_index.get('行き',[]) if '持って行' in e])
print('weird',[k for k in srv.experience_index if not k.startswith('__') and ('ませんで' in k or '持っ' in k)])
