import sys,os,tempfile,threading,json,urllib.request
sys.path.insert(0,'.')
tmp=tempfile.mkdtemp();os.environ['MEMORY_PATH']=tmp+'/memory.pt';os.environ['KNOWLEDGE_PATH']=tmp+'/knowledge.json';os.environ['EXPERIENCE_PATH']=tmp+'/experience.jsonl';os.environ['EXPERIENCE_INDEX_PATH']=tmp+'/index.json';os.environ['IMPORTANCE_PATH']=tmp+'/importance.json'
import memory_server as srv
from http.server import ThreadingHTTPServer
server=ThreadingHTTPServer(('127.0.0.1',0),srv.Handler);port=server.server_address[1];threading.Thread(target=server.serve_forever,daemon=True).start()
def post(c):
 body=json.dumps({'messages':[{'role':'user','content':c}],'temperature':0,'max_tokens':80},ensure_ascii=False).encode();req=urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions',data=body,headers={'Content-Type':'application/json'},method='POST')
 return json.loads(urllib.request.urlopen(req,timeout=30).read())['choices'][0]['message']['content']
def scenario(label,msgs):
 srv.experience_index.clear();srv.knowledge_index.clear()
 out=[post(x) for x in msgs];events={k:v for k,v in srv.experience_index.items() if not k.startswith('__')}
 print(label,out,'events',events,'knowledge',srv.knowledge_index)
scenario('write',['昨日2時間映画を見なかった'])
scenario('canonical-write',['昨日映画を2時間見なかった'])
scenario('minutes',['昨日30分映画を見なかった'])
scenario('count',['昨日2回映画を見なかった'])
scenario('malformed',['昨日十十時間映画を見なかった'])
scenario('future',['明日2時間映画を見なかった'])
scenario('suru',['昨日2時間確認しなかった'])
scenario('attributive',['昨日2時間の映画を見なかった'])
scenario('positive-control',['昨日2時間映画を見た'])
server.shutdown()
