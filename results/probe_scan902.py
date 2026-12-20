import sys, os, json
from pathlib import Path
ROOT = Path('/home/ubuntu/repos/cpu-llm')
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
    os.environ[name] = str(ROOT/'results'/('scan902_'+name.lower()))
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
# object frame てみた verbatim write — query entailment check
post('昨日本を読んでみた')
print('q1 読んだ？:', post('昨日読んだ？')[:36])
print('q2 読んでみた？:', post('昨日読んでみた？')[:36])
print('q3 recall:', post('本の経験は？')[:36])
srv.experience_index.clear()
post('昨日映画を見てみた')
print('q4 見た？:', post('昨日見た？')[:36])
srv.experience_index.clear()
# correction compose check
post('昨日本を読んでみた')
print('corr:', post('いや、2時間読んだ')[:20])
print('state:', {k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
server.shutdown()
