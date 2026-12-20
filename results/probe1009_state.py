import json, os, sys, threading, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
 os.environ[name]=str(ROOT/'results'/('probe1009s_'+name.lower()))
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
print('writecasual',repr(post('昨日螺鈿鏡見に行ってこなかった')))
for q in ['昨日螺鈿鏡を見に行ってこなかった？','昨日螺鈿鏡見に行ってこなかった？','螺鈿鏡見に行ってこなかった？','昨日螺鈿鏡を見に行ってきませんでしたか？','一昨日螺鈿鏡を見に行ってこなかった？','昨日螺鈿鏡を食べに行ってこなかった？','昨日螺鈿鏡を見なかった？','昨日螺鈿鏡を見に行ってきた？']:
 print('qcasual',q,repr(post(q)))
print('writepolite',repr(post('昨日蒔絵硯見に行ってきませんでした')))
for q in ['昨日蒔絵硯を見に行ってきませんでしたか？','昨日蒔絵硯見に行ってこなかった？','蒔絵硯見に行ってこなかった？']:
 print('qpolite',q,repr(post(q)))
print('negdest',repr(post('昨日蛇目傘立てに行ってこなかった')))
print('negdestq',repr(post('昨日蛇目傘立てに行ってこなかった？')))
print('corrbase write',repr(post('昨日象牙印見に行ってこなかった')))
print('corrbase ack',repr(post('いや、行ってきた')))
print('corrbase q',repr(post('昨日象牙印を見に行ってきた？')))
print('corrfull write',repr(post('昨日銀蒔絵見に行ってきませんでした')))
print('corrfull ack',repr(post('いや、見に行ってきました')))
print('corrfull q',repr(post('昨日銀蒔絵を見に行ってきましたか？')))
print('corrnegbase write',repr(post('昨日錫制杯を見に行ってきた')))
print('corrnegbase ack',repr(post('いや、行ってこなかった')))
print('corrnegbase q',repr(post('昨日錫制杯を見に行ってこなかった？')))
print('corrnegfull write',repr(post('昨日白磁皿を見に行ってきました')))
print('corrnegfull ack',repr(post('いや、見に行ってきませんでした')))
print('corrnegfull q',repr(post('昨日白磁皿を見に行ってきませんでしたか？')))
print('corrbase stale',repr(post('昨日象牙印を見に行ってこなかった？')))
print('corrfull stale',repr(post('昨日銀蒔絵を見に行ってきませんでしたか？')))
print('corrnegbase stalepos',repr(post('昨日錫制杯を見に行ってきた？')))
print('corrnegfull stalepos',repr(post('昨日白磁皿を見に行ってきましたか？')))
print('STATE象牙',srv.experience_index.get('象牙印'))
print('STATE銀',srv.experience_index.get('銀蒔絵'))
print('STATE錫',srv.experience_index.get('錫制杯'))
print('STATE白',srv.experience_index.get('白磁皿'))
