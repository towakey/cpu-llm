import sys,os,tempfile,threading,json,urllib.request,cProfile,pstats
sys.path.insert(0,'.')
tmp=tempfile.mkdtemp();os.environ['MEMORY_PATH']=tmp+'/memory.pt';os.environ['KNOWLEDGE_PATH']=tmp+'/knowledge.json';os.environ['EXPERIENCE_PATH']=tmp+'/experience.jsonl';os.environ['EXPERIENCE_INDEX_PATH']=tmp+'/index.json';os.environ['IMPORTANCE_PATH']=tmp+'/importance.json'
import memory_server as srv
from http.server import ThreadingHTTPServer
server=ThreadingHTTPServer(('127.0.0.1',0),srv.Handler);port=server.server_address[1];threading.Thread(target=server.serve_forever,daemon=True).start()
def post(c):
 body=json.dumps({'messages':[{'role':'user','content':c}],'temperature':0,'max_tokens':80},ensure_ascii=False).encode();req=urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions',data=body,headers={'Content-Type':'application/json'},method='POST')
 return json.loads(urllib.request.urlopen(req).read())['choices'][0]['message']['content']
post('日本の首都は東京です');srv.memory_state=None
for x in ['昨日映画を見た','一昨日ラーメンを食べた','先週歯医者に行った']:post(x);srv.memory_state=None
pr=cProfile.Profile();pr.enable()
for _ in range(20):post('昨日何した？');srv.memory_state=None
pr.disable();pstats.Stats(pr).sort_stats('cumulative').print_stats(25)
server.shutdown()
