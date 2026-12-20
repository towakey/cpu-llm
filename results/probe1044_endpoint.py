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
 print(label,'write',post(write),'corr',post(correction),'index',dict(srv.experience_index))
scenario('duration','昨日2時間否測台行かなかった','いや、3時間否測台行かなかった')
scenario('duration-time','昨日2時間否測台行かなかった','いや、昨日3時間否測台行かなかった')
scenario('length','昨日20メートル否測台行かなかった','いや、30メートル否測台行かなかった')
scenario('cross-type','昨日2時間否測台行かなかった','いや、30メートル否測台行かなかった')
scenario('no-old-quantity','昨日否測台行かなかった','いや、3時間否測台行かなかった')
scenario('positive-target','昨日2時間否測台行った','いや、3時間否測台行かなかった')
server.shutdown()
