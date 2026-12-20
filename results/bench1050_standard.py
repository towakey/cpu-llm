import sys,os,tempfile,threading,json,urllib.request,time
sys.path.insert(0,'.')
tmp=tempfile.mkdtemp();os.environ['MEMORY_PATH']=tmp+'/memory.pt';os.environ['KNOWLEDGE_PATH']=tmp+'/knowledge.json';os.environ['EXPERIENCE_PATH']=tmp+'/experience.jsonl';os.environ['EXPERIENCE_INDEX_PATH']=tmp+'/index.json';os.environ['IMPORTANCE_PATH']=tmp+'/importance.json'
import memory_server as srv
from http.server import ThreadingHTTPServer
server=ThreadingHTTPServer(('127.0.0.1',0),srv.Handler);port=server.server_address[1];threading.Thread(target=server.serve_forever,daemon=True).start()
def post(c):
 body=json.dumps({'messages':[{'role':'user','content':c}],'temperature':0,'max_tokens':80},ensure_ascii=False).encode();req=urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions',data=body,headers={'Content-Type':'application/json'},method='POST')
 return json.loads(urllib.request.urlopen(req,timeout=30).read())['choices'][0]['message']['content']
def timed_once(content):
 srv.memory_state=None
 t=time.time();post(content)
 return round((time.time()-t)*1000)
post('こんにちは')
writes=['昨日映画を見た','今日寿司を食べた','先週本を読んだ']
write_ts=[timed_once(x) for x in writes]
queries=['昨日映画を見た？','今日寿司を食べた？','先週本を読んだ？']
query_ts=[timed_once(x) for x in queries]
print('write latency:',write_ts,'avg',round(sum(write_ts)/len(write_ts)),'ms')
print('query latency:',query_ts,'avg',round(sum(query_ts)/len(query_ts)),'ms')
print('sample write check:',post('昨日映画を見た？'))
server.shutdown()
