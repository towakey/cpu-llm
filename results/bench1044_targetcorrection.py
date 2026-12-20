import sys,os,tempfile,threading,json,urllib.request,time
sys.path.insert(0,'.')
tmp=tempfile.mkdtemp();os.environ['MEMORY_PATH']=tmp+'/memory.pt';os.environ['KNOWLEDGE_PATH']=tmp+'/knowledge.json';os.environ['EXPERIENCE_PATH']=tmp+'/experience.jsonl';os.environ['EXPERIENCE_INDEX_PATH']=tmp+'/index.json';os.environ['IMPORTANCE_PATH']=tmp+'/importance.json'
import memory_server as srv
from http.server import ThreadingHTTPServer
server=ThreadingHTTPServer(('127.0.0.1',0),srv.Handler);port=server.server_address[1];threading.Thread(target=server.serve_forever,daemon=True).start()
def post(c):
 body=json.dumps({'messages':[{'role':'user','content':c}],'temperature':0,'max_tokens':80},ensure_ascii=False).encode();req=urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions',data=body,headers={'Content-Type':'application/json'},method='POST')
 return json.loads(urllib.request.urlopen(req,timeout=30).read())['choices'][0]['message']['content']
post('昨日2時間否訂台行かなかった');post('いや、3時間否訂台行かなかった');srv.memory_state=None
ts=[]
for _ in range(30):
 srv.experience_index.clear();srv.knowledge_index.clear()
 post('昨日2時間否訂台行かなかった');srv.memory_state=None
 t=time.time();post('いや、3時間否訂台行かなかった');ts.append(time.time()-t);srv.memory_state=None
print('target negative movement quantity correction ms avg/min/max',round(sum(ts)/len(ts)*1000,1),round(min(ts)*1000,1),round(max(ts)*1000,1),'n',len(ts))
server.shutdown()
