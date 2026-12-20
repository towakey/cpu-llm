import sys, os, json
from pathlib import Path
ROOT = Path('/home/ubuntu/repos/cpu-llm')
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
    os.environ[name] = str(ROOT/'results'/('scan914_'+name.lower()))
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
# when/where/companion query vein against standard memory
post('昨日母と計測館で泳いだ')
for q in ['いつ泳いだ？','どこで泳いだ？','誰と泳いだ？','誰と泳いだっけ？','どこで泳いだっけ？','いつ泳いだっけ？','泳いだのいつ？','泳いだのどこ？','泳いだの誰と？','何時に泳いだ？','どこ泳いだ？','誰とだっけ？']:
    r = post(q)
    deny = '覚えていません' in r or 'すみません' in r
    print(f'{q!r}: {"DENY **" if deny else "ok  "} {r[:30]!r}')
server.shutdown()
