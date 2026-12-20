exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
def corr(label,write,correction,queries=()):
 srv.experience_index.clear();srv.knowledge_index.clear();w=post(write);c=post(correction);events={k:v for k,v in srv.experience_index.items() if not k.startswith('__')};print(label,'w',w,'c',c,'events',events)
 for q in queries: print(' ',q,'=>',post(q))
base='昨日2時間立体映画を見なかった'
for label,c in [
 ('full-objectless','いや、3時間見なかった'),('full-explicit-lead','いや、3時間立体映画を見なかった'),('full-explicit-canonical','いや、立体映画を3時間見なかった'),('bare-dake','いや、3時間だけ'),('bare-datta','いや、3時間だった'),('explicit-time','いや、昨日3時間見なかった'),('wrong-time','いや、おととい3時間見なかった'),('same','いや、2時間見なかった'),('minutes','いや、30分見なかった'),('notation','いや、３時間見なかった'),('polite','いや、3時間見ませんでした'),('positive-inverse','いや、3時間見た'),('positive-inverse-explicit','いや、3時間立体映画を見た'),('length','いや、30メートル見なかった'),('count','いや、3回見なかった'),('malformed','いや、十十時間見なかった')]:
 corr(label,base,c,['昨日立体映画を3時間見なかった？','昨日立体映画を2時間見なかった？','昨日立体映画を3時間見た？'])
corr('adjunct-drop','昨日母と2時間立体映画を見なかった','いや、3時間見なかった',['昨日母と立体映画を3時間見なかった？'])
corr('adjunct-same','昨日母と2時間立体映画を見なかった','いや、母と3時間見なかった',['昨日母と立体映画を3時間見なかった？'])
corr('adjunct-wrong','昨日母と2時間立体映画を見なかった','いや、父と3時間見なかった',['昨日母と立体映画を2時間見なかった？'])
server.shutdown()
