import sys,os,tempfile,threading,json,urllib.request
sys.path.insert(0,'.')
tmp=tempfile.mkdtemp();os.environ['MEMORY_PATH']=tmp+'/memory.pt';os.environ['KNOWLEDGE_PATH']=tmp+'/knowledge.json';os.environ['EXPERIENCE_PATH']=tmp+'/experience.jsonl';os.environ['EXPERIENCE_INDEX_PATH']=tmp+'/index.json';os.environ['IMPORTANCE_PATH']=tmp+'/importance.json'
import memory_server as srv
from http.server import ThreadingHTTPServer
server=ThreadingHTTPServer(('127.0.0.1',0),srv.Handler);port=server.server_address[1];threading.Thread(target=server.serve_forever,daemon=True).start()
def post(c):
 body=json.dumps({'messages':[{'role':'user','content':c}],'temperature':0,'max_tokens':80},ensure_ascii=False).encode();req=urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions',data=body,headers={'Content-Type':'application/json'},method='POST')
 return json.loads(urllib.request.urlopen(req,timeout=30).read())['choices'][0]['message']['content']
def scenario(label, write, correction, queries=()):
 srv.experience_index.clear();srv.knowledge_index.clear()
 w=post(write);c=post(correction);qs=[post(q) for q in queries];events={k:v for k,v in srv.experience_index.items() if not k.startswith('__')}
 print(label,'w',w,'c',c,'events',events,'qs',qs)
scenario('query-after','昨日2時間困らなかった','いや、3時間困らなかった',('昨日3時間困らなかった？','昨日2時間困らなかった？','困りの経験は？'))
scenario('notation','昨日二時間困らなかった','いや、３時間困らなかった')
scenario('polite-old','昨日2時間困りませんでした','いや、3時間困らなかった')
scenario('polite-input','昨日2時間困らなかった','いや、3時間困りませんでした')
scenario('adjunct-same','昨日母と2時間困らなかった','いや、母と3時間困らなかった')
scenario('adjunct-drop','昨日母と2時間困らなかった','いや、3時間困らなかった')
scenario('adjunct-wrong','昨日母と2時間困らなかった','いや、父と3時間困らなかった')
scenario('time-mismatch','昨日2時間困らなかった','いや、おととい3時間困らなかった')
scenario('same-quantity','昨日2時間困らなかった','いや、2時間困らなかった')
scenario('count','昨日2時間困らなかった','いや、3回困らなかった')
scenario('malformed','昨日2時間困らなかった','いや、十十時間困らなかった')
scenario('positive-quantity','昨日2時間困った','いや、3時間困らなかった')
scenario('positive-same','昨日2時間困った','いや、2時間困らなかった')
scenario('cross-type-reverse','昨日25メートル泳がなかった','いや、3時間泳がなかった')
server.shutdown()
