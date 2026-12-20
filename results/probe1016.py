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
for obj,kind in [('幼鳥','連れ'),('水筒','持っ')]:
 print('\n',obj,kind)
 for write,queries in [
  (f'昨日{obj}{kind}て来た',[f'昨日{obj}{kind}て来た？',f'昨日{obj}{kind}てきた？',f'{obj}{kind}て来た？',f'昨日{obj}{kind}た？']),
  (f'昨日{obj}{kind}て行って来た',[f'昨日{obj}{kind}て行って来た？',f'昨日{obj}{kind}て行ってきた？',f'{obj}{kind}て行って来た？']),
  (f'昨日{obj}{kind}て来なかった',[f'昨日{obj}{kind}て来なかった？',f'昨日{obj}{kind}てこなかった？',f'昨日{obj}{kind}て来ました？']),
 ]:
  srv.experience_index.clear();srv.memory_state=None
  print('write',write,repr(post(write)),srv.experience_index.get(obj))
  for q in queries:print('q',q,repr(post(q)))
 # polite write negative/positive
 for write,q in [(f'昨日{obj}{kind}て来ました',f'昨日{obj}{kind}て来ましたか？'),(f'昨日{obj}{kind}て来ませんでした',f'昨日{obj}{kind}て来ませんでしたか？')]:
  srv.experience_index.clear();srv.memory_state=None
  print('write polite',write,repr(post(write)),srv.experience_index.get(obj),'q',repr(post(q)))
 # future
 for write,queries in [(f'明日{obj}{kind}て来る',[f'明日{obj}{kind}て来る？',f'明日{obj}{kind}てくる？']), (f'明日{obj}{kind}て行って来る',[f'明日{obj}{kind}て行って来る？',f'明日{obj}{kind}て行ってくる？'])]:
  srv.experience_index.clear();srv.memory_state=None
  print('write future',write,repr(post(write)),srv.experience_index.get(obj))
  for q in queries:print('q',q,repr(post(q)))
# correction
srv.experience_index.clear();srv.memory_state=None
print('corr write',repr(post('昨日幼鳥連れて行って来た')),srv.experience_index.get('幼鳥'))
print('corr ack',repr(post('いや、連れて行って来なかった')),srv.experience_index.get('幼鳥'))
print('corr q',repr(post('昨日幼鳥連れて行って来なかった？')))
print('corr q std',repr(post('昨日幼鳥連れて行ってこなかった？')))
server.shutdown()
