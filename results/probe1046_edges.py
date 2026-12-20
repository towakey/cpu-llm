import sys,os,tempfile,threading,json,urllib.request
sys.path.insert(0,'.')
tmp=tempfile.mkdtemp();os.environ['MEMORY_PATH']=tmp+'/memory.pt';os.environ['KNOWLEDGE_PATH']=tmp+'/knowledge.json';os.environ['EXPERIENCE_PATH']=tmp+'/experience.jsonl';os.environ['EXPERIENCE_INDEX_PATH']=tmp+'/index.json';os.environ['IMPORTANCE_PATH']=tmp+'/importance.json'
import memory_server as srv
from http.server import ThreadingHTTPServer
server=ThreadingHTTPServer(('127.0.0.1',0),srv.Handler);port=server.server_address[1];threading.Thread(target=server.serve_forever,daemon=True).start()
def post(c):
 body=json.dumps({'messages':[{'role':'user','content':c}],'temperature':0,'max_tokens':80},ensure_ascii=False).encode();req=urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions',data=body,headers={'Content-Type':'application/json'},method='POST')
 return json.loads(urllib.request.urlopen(req,timeout=30).read())['choices'][0]['message']['content']
def scenario(label,write,queries=(),correction=None):
 srv.experience_index.clear();srv.knowledge_index.clear()
 w=post(write);qs=[post(q) for q in queries];c=post(correction) if correction else None;events={k:v for k,v in srv.experience_index.items() if not k.startswith('__')}
 print(label,'w',w,'qs',qs,'c',c,'events',events)
scenario('basic','昨日2時間困らなかった',('昨日2時間困らなかった？','昨日２時間困らなかった？','昨日二時間困らなかった？','昨日3時間困らなかった？','昨日困らなかった？','昨日2時間困った？','昨日3時間困った？','困りの経験は？'))
scenario('kanji-write','昨日二時間困らなかった',('昨日2時間困らなかった？','昨日２時間困らなかった？'))
scenario('fullwidth-write','昨日２時間困らなかった',('昨日2時間困らなかった？','昨日二時間困らなかった？'))
scenario('minutes','昨日30分困らなかった',('昨日30分困らなかった？','昨日1時間困らなかった？'))
scenario('polite','昨日2時間困りませんでした',('昨日2時間困りませんでした？','昨日2時間困らなかった？'))
scenario('adjunct','昨日母と2時間困らなかった',('昨日母と2時間困らなかった？','昨日2時間困らなかった？'))
scenario('count','昨日2回困らなかった')
scenario('malformed','昨日十十時間困らなかった')
scenario('future','明日2時間困らなかった')
scenario('negcorr','昨日2時間困らなかった',correction='いや、3時間困らなかった')
scenario('poscorr-same','昨日2時間困った',correction='いや、2時間困らなかった')
scenario('poscorr-quantity','昨日2時間困った',correction='いや、3時間困らなかった')
server.shutdown()
