import json, os, sys, threading, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
 os.environ[name]=str(ROOT/'results'/('probe1015x_'+name.lower()))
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
for obj,act,qs in [
 ('双子','連れて行ってくる',['明日双子連れて行ってくる？','明日双子連れて行ってきますか？','双子連れて行ってくる？','明後日双子連れて行ってくる？','明日双子連れて行く？']),
 ('園児','連れて行ってきます',['明日園児連れて行ってきますか？','明日園児連れて行ってくる？','園児連れて行ってくる？']),
 ('水筒','持って行ってくる',['明日水筒持って行ってくる？','明日水筒持って行ってきますか？','水筒持って行ってくる？','明日水筒持って行く？']),
 ('弁当箱','持って行ってきます',['明日弁当箱持って行ってきますか？','明日弁当箱持って行ってくる？','弁当箱持って行ってくる？']),
 ('老犬','連れて行く',['明日老犬連れて行く？','明日老犬連れて行きますか？','老犬連れて行く？']),
 ('雨傘','持って行く',['明日雨傘持って行く？','明日雨傘持って行きますか？','雨傘持って行く？']),
 ('仔犬','連れてくる',['明日仔犬連れてくる？','明日仔犬連れてきますか？','仔犬連れてくる？']),
 ('工具箱','持ってくる',['明日工具箱持ってくる？','明日工具箱持ってきますか？','工具箱持ってくる？']),
]:
 print('write',obj,act,repr(post('明日'+obj+act)))
 for q in qs: print('q',obj,q,repr(post(q)))
print('cancel explicit',repr(post('やっぱり明日双子を連れて行ってくるのやめた')),srv.experience_index.get('双子'),repr(post('明日双子連れて行ってくる？')))
print('rewrite',repr(post('明日双子連れて行ってくる')))
print('cancel dropwo',repr(post('やっぱり明日双子連れて行ってくるのやめた')),srv.experience_index.get('双子'),repr(post('明日双子連れて行ってくる？')))
print('cancel simple dropwo write',repr(post('明日腹話術見る')))
print('cancel simple dropwo',repr(post('やっぱり明日腹話術見るのやめた')),srv.experience_index.get('腹話術'),repr(post('明日腹話術見る？')))
print('weird',[k for k in srv.experience_index if not k.startswith('__') and ('やっぱり' in k or 'のやめ' in k)])
