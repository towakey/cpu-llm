import sys,os,threading,json,urllib.request
sys.path.insert(0,'.')
base='results/debug1043state/'
os.environ['MEMORY_PATH']=base+'memory.pt';os.environ['KNOWLEDGE_PATH']=base+'knowledge.json';os.environ['EXPERIENCE_PATH']=base+'experience.jsonl';os.environ['EXPERIENCE_INDEX_PATH']=base+'index.json';os.environ['IMPORTANCE_PATH']=base+'importance.json'
import memory_server as srv
from http.server import ThreadingHTTPServer
server=ThreadingHTTPServer(('127.0.0.1',0),srv.Handler);port=server.server_address[1];threading.Thread(target=server.serve_forever,daemon=True).start()
def post(c):
 body=json.dumps({'messages':[{'role':'user','content':c}],'temperature':0,'max_tokens':120},ensure_ascii=False).encode();req=urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions',data=body,headers={'Content-Type':'application/json'},method='POST')
 return json.loads(urllib.request.urlopen(req,timeout=60).read())['choices'][0]['message']['content']
print(repr(post('17日後は何をする？')))
print('target-events',[e for e in srv.experience_index.get('組曲',[])+srv.experience_index.get('序曲',[])+srv.experience_index.get('夜曲',[])])
server.shutdown()
