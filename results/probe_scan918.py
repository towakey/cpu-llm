import sys, os, json
from pathlib import Path
ROOT = Path('/home/ubuntu/repos/cpu-llm')
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
    os.environ[name] = str(ROOT/'results'/('scan918_'+name.lower()))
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
def state():
    return {k:v for k,v in srv.experience_index.items() if not k.startswith('__')}
# season-current events (dec 20): winter/illumination/travel-home vein
cases = [
    '昨日イルミネーションを見た',
    '昨日クリスマスケーキを予約した',
    '昨日コタツを出した',
    '昨日手袋を買った',
    '昨日カイロを貼った',
    '昨日風邪薬を飲んだ',
    '昨日インフルの予防接種をした',
    '昨日年末の挨拶をした',
    '昨日お歳暮を送った',
    '昨日餅を買った',
    '昨日正月の準備をした',
    '明日帰省する予定',
    '昨日寒波が来た',
]
for text in cases:
    srv.experience_index.clear()
    ack = post(text)
    st = state()
    print(f'{text!r}: ack={ack[:10]!r} keys={list(st.keys())} mem={list(st.values())[:1]}')
server.shutdown()
