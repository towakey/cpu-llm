import sys,os,tempfile,threading,json,urllib.request
sys.path.insert(0,'.')
tmp=tempfile.mkdtemp();os.environ['MEMORY_PATH']=tmp+'/memory.pt';os.environ['KNOWLEDGE_PATH']=tmp+'/knowledge.json';os.environ['EXPERIENCE_PATH']=tmp+'/experience.jsonl';os.environ['EXPERIENCE_INDEX_PATH']=tmp+'/index.json';os.environ['IMPORTANCE_PATH']=tmp+'/importance.json'
import memory_server as srv
from http.server import ThreadingHTTPServer
server=ThreadingHTTPServer(('127.0.0.1',0),srv.Handler);port=server.server_address[1];threading.Thread(target=server.serve_forever,daemon=True).start()
def post(c):
 body=json.dumps({'messages':[{'role':'user','content':c}],'temperature':0,'max_tokens':80},ensure_ascii=False).encode();req=urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions',data=body,headers={'Content-Type':'application/json'},method='POST')
 return json.loads(urllib.request.urlopen(req,timeout=30).read())['choices'][0]['message']['content']
for text in ['昨日2時間泳がなかった','昨日30分泳がなかった','昨日二時間泳がなかった','昨日2時間走らなかった','昨日2時間働かなかった','昨日2時間否測台行かなかった','昨日2回泳がなかった','昨日十十時間泳がなかった']:
 print('parse',text,srv.parse_event_write(text))
srv.experience_index.clear();srv.knowledge_index.clear()
for text in ['昨日2時間泳がなかった','昨日2時間泳がなかった？','昨日3時間泳がなかった？','昨日泳がなかった？','昨日2時間泳いだ？','泳ぎの経験は？']:
 print('post',text,post(text),'index',{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
server.shutdown()
