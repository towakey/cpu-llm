import sys,os,tempfile,threading,json,urllib.request
sys.path.insert(0,'.')
tmp=tempfile.mkdtemp();os.environ['MEMORY_PATH']=tmp+'/memory.pt';os.environ['KNOWLEDGE_PATH']=tmp+'/knowledge.json';os.environ['EXPERIENCE_PATH']=tmp+'/experience.jsonl';os.environ['EXPERIENCE_INDEX_PATH']=tmp+'/index.json';os.environ['IMPORTANCE_PATH']=tmp+'/importance.json'
import memory_server as srv
from http.server import ThreadingHTTPServer
server=ThreadingHTTPServer(('127.0.0.1',0),srv.Handler);port=server.server_address[1];threading.Thread(target=server.serve_forever,daemon=True).start()
def post(c):
 body=json.dumps({'messages':[{'role':'user','content':c}],'temperature':0,'max_tokens':80},ensure_ascii=False).encode();req=urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions',data=body,headers={'Content-Type':'application/json'},method='POST')
 return json.loads(urllib.request.urlopen(req,timeout=30).read())['choices'][0]['message']['content']
def scenario(label, write, correction):
 srv.experience_index.clear();srv.knowledge_index.clear()
 w=post(write);c=post(correction);events={k:v for k,v in srv.experience_index.items() if not k.startswith('__')}
 print(label,'w',w,'c',c,'events',events)
scenario('duration','昨日2時間困った','いや、3時間困らなかった')
scenario('length-control','昨日25メートル泳いだ','いや、50メートル泳がなかった')
scenario('length-same','昨日25メートル泳いだ','いや、25メートル泳がなかった')
scenario('duration-same','昨日2時間困った','いや、2時間困らなかった')
scenario('cross-type','昨日2時間困った','いや、30メートル困らなかった')
scenario('cross-reverse','昨日25メートル泳いだ','いや、3時間泳がなかった')
scenario('minutes','昨日30分困った','いや、1時間困らなかった')
scenario('notation','昨日二時間困った','いや、３時間困らなかった')
scenario('adjunct-same','昨日母と2時間困った','いや、母と3時間困らなかった')
scenario('adjunct-drop','昨日母と2時間困った','いや、3時間困らなかった')
scenario('adjunct-wrong','昨日母と2時間困った','いや、父と3時間困らなかった')
scenario('time-mismatch','昨日2時間困った','いや、おととい3時間困らなかった')
scenario('count','昨日2時間困った','いや、3回困らなかった')
scenario('malformed','昨日2時間困った','いや、十十時間困らなかった')
scenario('future','明日2時間困る予定','いや、3時間困らなかった')
server.shutdown()
