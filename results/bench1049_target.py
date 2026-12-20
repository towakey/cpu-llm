import sys,os,tempfile,threading,json,urllib.request,time
sys.path.insert(0,'.')
tmp=tempfile.mkdtemp();os.environ['MEMORY_PATH']=tmp+'/memory.pt';os.environ['KNOWLEDGE_PATH']=tmp+'/knowledge.json';os.environ['EXPERIENCE_PATH']=tmp+'/experience.jsonl';os.environ['EXPERIENCE_INDEX_PATH']=tmp+'/index.json';os.environ['IMPORTANCE_PATH']=tmp+'/importance.json'
import memory_server as srv
from http.server import ThreadingHTTPServer
server=ThreadingHTTPServer(('127.0.0.1',0),srv.Handler);port=server.server_address[1];threading.Thread(target=server.serve_forever,daemon=True).start()
def post(c):
 body=json.dumps({'messages':[{'role':'user','content':c}],'temperature':0,'max_tokens':80},ensure_ascii=False).encode();req=urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions',data=body,headers={'Content-Type':'application/json'},method='POST')
 return json.loads(urllib.request.urlopen(req,timeout=30).read())['choices'][0]['message']['content']
post('こんにちは')
writes=[];queries=[]
for _ in range(30):
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
 t=time.time();post('昨日2時間立体映画を見なかった');writes.append(time.time()-t)
 srv.memory_state=None
 t=time.time();post('昨日立体映画を2時間見なかった？');queries.append(time.time()-t)
print('target object negative duration write ms avg/min/max',round(sum(writes)/len(writes)*1000,1),round(min(writes)*1000,1),round(max(writes)*1000,1),'n',len(writes))
print('target exact query ms avg/min/max',round(sum(queries)/len(queries)*1000,1),round(min(queries)*1000,1),round(max(queries)*1000,1),'n',len(queries))
server.shutdown()
