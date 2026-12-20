import sys,os,json,tempfile,threading,urllib.request
sys.path.insert(0,'.')
tmp=tempfile.mkdtemp()
os.environ['MEMORY_PATH']=tmp+'/memory.pt';os.environ['KNOWLEDGE_PATH']=tmp+'/knowledge.json';os.environ['EXPERIENCE_PATH']=tmp+'/experience.jsonl';os.environ['EXPERIENCE_INDEX_PATH']=tmp+'/index.json';os.environ['IMPORTANCE_PATH']=tmp+'/importance.json'
import memory_server as srv
from http.server import ThreadingHTTPServer
server=ThreadingHTTPServer(('127.0.0.1',0),srv.Handler);port=server.server_address[1]
threading.Thread(target=server.serve_forever,daemon=True).start()
def post(c):
 body=json.dumps({'messages':[{'role':'user','content':c}],'temperature':0.0,'max_tokens':80},ensure_ascii=False).encode()
 req=urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions',data=body,headers={'Content-Type':'application/json'},method='POST')
 return json.loads(urllib.request.urlopen(req,timeout=60).read())['choices'][0]['message']['content']
for write,qs in [
('昨日映画ばかり見た',['昨日映画ばかり見た？','昨日映画見た？','映画ばかり見た？','映画見た？','昨日何した？']),
('昨日寿司ばっかり食べた',['昨日寿司ばっかり食べた？','昨日寿司食べた？','寿司食べた？']),
('明日映画ばかり見る',['明日映画ばかり見る？','明日映画見る？','映画ばかり見る？']),
('昨日映画ばかり見なかった',['昨日映画ばかり見なかった？','昨日映画見なかった？']),
]:
 srv.experience_index.clear();srv.memory_state=None
 print('write',write,repr(post(write)),srv.experience_index)
 for q in qs:print('q',q,repr(post(q)))
server.shutdown()
