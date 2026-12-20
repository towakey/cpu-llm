import sys,os,tempfile,threading,json,urllib.request
sys.path.insert(0,'.')
tmp=tempfile.mkdtemp();os.environ['MEMORY_PATH']=tmp+'/memory.pt';os.environ['KNOWLEDGE_PATH']=tmp+'/knowledge.json';os.environ['EXPERIENCE_PATH']=tmp+'/experience.jsonl';os.environ['EXPERIENCE_INDEX_PATH']=tmp+'/index.json';os.environ['IMPORTANCE_PATH']=tmp+'/importance.json'
import memory_server as srv
from http.server import ThreadingHTTPServer
server=ThreadingHTTPServer(('127.0.0.1',0),srv.Handler);port=server.server_address[1];threading.Thread(target=server.serve_forever,daemon=True).start()
def post(c):
 body=json.dumps({'messages':[{'role':'user','content':c}],'temperature':0,'max_tokens':80},ensure_ascii=False).encode();req=urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions',data=body,headers={'Content-Type':'application/json'},method='POST')
 return json.loads(urllib.request.urlopen(req,timeout=30).read())['choices'][0]['message']['content']
def scenario(label, write, queries):
 srv.experience_index.clear();srv.knowledge_index.clear()
 w=post(write);out=[(q,post(q)) for q in queries];events={k:v for k,v in srv.experience_index.items() if not k.startswith('__')}
 print(label,'w',w,'events',events)
 for q,a in out: print(' ',q,'=>',a)
scenario('basic','昨日2時間映画を見なかった',[
 '昨日2時間映画を見なかった？','昨日映画を2時間見なかった？','昨日映画を見なかった？','昨日映画を3時間見なかった？',
 '昨日映画を2時間見た？','昨日映画を3時間見た？','映画の経験は？'])
scenario('notation','昨日二時間映画を見なかった',['昨日２時間映画を見なかった？','昨日映画を二時間見なかった？','昨日映画を2時間見なかった？'])
scenario('polite','昨日2時間映画を見ませんでした',['昨日映画を2時間見なかった？','昨日映画を2時間見ませんでしたか'])
scenario('adjunct','昨日母と2時間映画を見なかった',['昨日母と映画を2時間見なかった？','昨日映画を2時間見なかった？','映画の経験は？'])
scenario('positive-notation','昨日二時間映画を見なかった',['昨日映画を2時間見た？','昨日映画を２時間見た？','昨日映画を3時間見た？'])
scenario('minutes','昨日30分映画を見なかった',['昨日映画を30分見なかった？','昨日映画を1時間見なかった？'])
server.shutdown()
