import sys, os, json
from pathlib import Path
ROOT = Path('/home/ubuntu/repos/cpu-llm')
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
    os.environ[name] = str(ROOT/'results'/('scan913_'+name.lower()))
sys.path.insert(0, str(ROOT))
import memory_server as srv
from http.server import ThreadingHTTPServer
import threading, urllib.request
server = ThreadingHTTPServer(('127.0.0.1', 0), srv.Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
port = server.server_address[1]
def post(text):
    body = json.dumps({'messages':[{'role':'user','content':text}]}).encode()
    req = urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions', data=body, headers={'Content-Type':'application/json'})
    return json.loads(urllib.request.urlopen(req, timeout=20).read())['choices'][0]['message']['content']
# correction compose on recent-coverage shapes: count units (#1411/#1416), てみた (#1413)
print('--- count unit correction compose')
post('昨日2セット泳いだ')
r = post('いや、3セット泳いだ')
print('set corr:', r[:10], {k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
srv.experience_index.clear()
post('昨日3冊読んだ')
r = post('いや、4冊読んだ')
print('satsu corr:', r[:10], {k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
srv.experience_index.clear()
print('--- てみた correction variants')
post('昨日泳いでみた')
r = post('いや、走ってみた')
print('tryform verbchange:', r[:10], {k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
srv.experience_index.clear()
post('昨日泳いでみた')
r = post('いや、泳がなかった')
print('tryform negcancel:', r[:10], {k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
srv.experience_index.clear()
print('--- query compose')
post('昨日2セット泳いだ')
print('q exact:', post('昨日2セット泳いだ？')[:24])
print('q bare:', post('昨日泳いだ？')[:24])
print('q recall:', post('泳ぎの経験は？')[:24])
server.shutdown()
