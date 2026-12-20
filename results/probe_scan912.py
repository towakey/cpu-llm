import sys, os, json
from pathlib import Path
ROOT = Path('/home/ubuntu/repos/cpu-llm')
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
    os.environ[name] = str(ROOT/'results'/('scan912_'+name.lower()))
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
# eval query vein: user writes eval, then asks about it
post('昨日の映画面白かった')
for q in ['昨日の映画面白かった？','映画面白かった？','映画どうだった？','昨日の映画どうだった？','映画はどうだった？','映画どう？']:
    r = post(q)
    print(f'{q!r}: {r[:34]!r}')
srv.experience_index.clear()
# multi-eval same topic
post('昨日の映画面白かった')
post('昨日の映画長かった')
print('multi-eval state:', {k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
srv.experience_index.clear()
# eval correction
post('昨日の映画面白かった')
r = post('いや、つまらなかった')
print('eval corr:', r[:14], {k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
srv.experience_index.clear()
# eval then opposite polarity query
post('昨日の映画面白かった')
print('opposite q:', post('昨日の映画つまらなかった？')[:34])
server.shutdown()
