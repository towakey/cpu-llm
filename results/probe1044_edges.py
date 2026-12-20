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
scenario('explicit-input','昨日2時間否測台行かなかった','いや、3時間否測台に行かなかった')
scenario('kanji-fullwidth','昨日二時間否測台行かなかった','いや、３時間否測台行かなかった')
scenario('polite-old','昨日2時間否測台行きませんでした','いや、3時間否測台行かなかった')
scenario('polite-input','昨日2時間否測台行かなかった','いや、3時間否測台行きませんでした')
scenario('adjunct-same','昨日母と2時間否測台行かなかった','いや、母と3時間否測台行かなかった')
scenario('adjunct-drop','昨日母と2時間否測台行かなかった','いや、3時間否測台行かなかった')
scenario('adjunct-wrong','昨日母と2時間否測台行かなかった','いや、父と3時間否測台行かなかった')
scenario('particle-same-he','昨日2時間否測台へ行かなかった','いや、3時間否測台へ行かなかった')
scenario('particle-mismatch','昨日2時間否測台に行かなかった','いや、3時間否測台へ行かなかった')
scenario('time-mismatch','昨日2時間否測台行かなかった','いや、おととい3時間否測台行かなかった')
scenario('same-quantity','昨日2時間否測台行かなかった','いや、2時間否測台行かなかった')
scenario('positive-same-polarity','昨日2時間否測台行った','いや、2時間否測台行かなかった')
scenario('positive-quantity-plus-polarity','昨日2時間否測台行った','いや、3時間否測台行かなかった')
scenario('count','昨日2時間否測台行かなかった','いや、3回否測台行かなかった')
scenario('malformed','昨日2時間否測台行かなかった','いや、十十時間否測台行かなかった')
scenario('query-after','昨日2時間否測台行かなかった','いや、3時間否測台行かなかった',('昨日3時間否測台行かなかった？','昨日2時間否測台行かなかった？','否測台の経験は？'))
server.shutdown()
