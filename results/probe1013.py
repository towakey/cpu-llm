import json, os, sys, threading, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
 os.environ[name]=str(ROOT/'results'/('probe1013_'+name.lower()))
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
fallback='すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。'
scenarios=[
 ('養子','連れて行った',['昨日養子連れて行った？','養子連れて行った？','昨日養子を連れて行きましたか？','一昨日養子連れて行った？','昨日養子連れて行かなかった？']),
 ('弟子','連れて行きました',['昨日弟子連れて行きましたか？','昨日弟子連れて行った？','弟子連れて行った？']),
 ('老人','連れて行かなかった',['昨日老人連れて行かなかった？','老人連れて行かなかった？','昨日老人連れて行きませんでしたか？','一昨日老人連れて行かなかった？','昨日老人連れなかった？','昨日老人連れて行った？']),
 ('病人','連れて行きませんでした',['昨日病人連れて行きませんでしたか？','昨日病人連れて行かなかった？','病人連れて行かなかった？']),
 ('子猫','連れて行ってきた',['昨日子猫連れて行ってきた？','子猫連れて行ってきた？','昨日子猫連れて行ってきましたか？','昨日子猫連れて行った？']),
 ('子犬','連れて行ってこなかった',['昨日子犬連れて行ってこなかった？','子犬連れて行ってこなかった？','昨日子犬連れて行ってきませんでしたか？','昨日子犬連れて行かなかった？']),
 ('幼猫','連れてこなかった',['昨日幼猫連れてこなかった？','幼猫連れてこなかった？','昨日幼猫連れてきませんでしたか？','昨日幼猫連れなかった？']),
 ('老猫','連れなかった',['昨日老猫連れなかった？','老猫連れなかった？','昨日老猫連れませんでしたか？']),
]
for obj,act,qs in scenarios:
 print('write',obj,act,repr(post('昨日'+obj+act)))
 for q in qs: print('q',obj,q,repr(post(q)))
print('corr write',repr(post('昨日後輩連れて行かなかった')))
print('corr ack',repr(post('いや、連れて行った')))
print('corr q',repr(post('昨日後輩連れて行った？')))
print('state後輩',srv.experience_index.get('後輩'))
print('corrneg write',repr(post('昨日娘連れて行ってきた')))
print('corrneg ack',repr(post('いや、連れて行ってこなかった')))
print('corrneg q',repr(post('昨日娘連れて行ってこなかった？')))
print('state娘',srv.experience_index.get('娘'))
print('weirdkeys',[k for k in srv.experience_index if not k.startswith('__') and ('連れ' in k or '昨日' in k)])
