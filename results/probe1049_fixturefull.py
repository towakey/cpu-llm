exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
def reset(): srv.experience_index.clear();srv.knowledge_index.clear()
fails=[]
def chk(name,cond):
 print(name,cond)
 if not cond:fails.append(name)
def empty(): return not srv.knowledge_index and [k for k in srv.experience_index if not k.startswith('__')]==[]
reset();w=post('昨日2時間立体映画を見なかった')
checks={
'write':w=='はい。',
'exactlead':post('昨日2時間立体映画を見なかった？')=='昨日立体映画を2時間見なかった。',
'exactcanon':post('昨日立体映画を2時間見なかった？')=='昨日立体映画を2時間見なかった。',
'negbare':post('昨日立体映画を見なかった？').startswith('すみません'),
'negdiff':post('昨日立体映画を3時間見なかった？').startswith('すみません'),
'possame':post('昨日立体映画を2時間見た？')=='昨日立体映画を2時間見なかった。',
'poslead':post('昨日2時間立体映画を見た？')=='昨日立体映画を2時間見なかった。',
'posbare':post('昨日立体映画を見た？').startswith('すみません'),
'posdiff':post('昨日立体映画を3時間見た？').startswith('すみません'),
'recall':post('立体映画の経験は？')=='昨日立体映画を2時間見なかった。',
'state':srv.experience_index.get('立体映画')==['昨日立体映画を2時間見なかった']}
for k,v in checks.items():chk(k,v)
scenarios=[
('canon','昨日立体映画を2時間見なかった','昨日立体映画を2時間見なかった',[]),
('kanji','昨日二時間立体映画を見なかった','昨日立体映画を二時間見なかった',[('昨日立体映画を2時間見なかった？','昨日立体映画を二時間見なかった。'),('昨日２時間立体映画を見なかった？','昨日立体映画を二時間見なかった。'),('昨日立体映画を2時間見た？','昨日立体映画を二時間見なかった。'),('昨日立体映画を２時間見た？','昨日立体映画を二時間見なかった。'),('昨日立体映画を3時間見なかった？','すみません')]),
('fullwidth','昨日２時間立体映画を見なかった','昨日立体映画を２時間見なかった',[('昨日立体映画を2時間見なかった？','昨日立体映画を２時間見なかった。'),('昨日立体映画を二時間見なかった？','昨日立体映画を２時間見なかった。')]),
('minutes','昨日30分立体映画を見なかった','昨日立体映画を30分見なかった',[('昨日立体映画を30分見なかった？','昨日立体映画を30分見なかった。'),('昨日立体映画を1時間見なかった？','すみません')]),
('polite','昨日2時間立体映画を見ませんでした','昨日立体映画を2時間見ませんでした',[('昨日立体映画を2時間見ませんでしたか','昨日立体映画を2時間見ませんでした。'),('昨日立体映画を2時間見なかった？','昨日立体映画を2時間見ませんでした。')]),
('adjunct','昨日母と2時間立体映画を見なかった','昨日立体映画を母と2時間見なかった',[('昨日母と立体映画を2時間見なかった？','昨日立体映画を母と2時間見なかった。')]),
('adjunctpost','昨日母と立体映画を2時間見なかった','昨日立体映画を母と2時間見なかった',[]),
('adjunctlead','昨日2時間母と立体映画を見なかった','昨日立体映画を母と2時間見なかった',[]),
('ha','昨日立体映画は2時間見なかった','昨日立体映画を2時間見なかった',[])]
for name,write,canonical,queries in scenarios:
 reset();ack=post(write);state=srv.experience_index.get('立体映画')==[canonical];chk(name+'-ack',ack=='はい。');chk(name+'-state',state)
 for q,exp in queries:
  got=post(q);chk(name+'-q-'+q,(got==exp) if exp!='すみません' else got.startswith('すみません'))
for name,text in [('count','昨日2回立体映画を見なかった'),('malformed','昨日十十時間立体映画を見なかった'),('future','明日2時間立体映画を見なかった'),('attributive','昨日2時間の立体映画を見なかった'),('duplicate','昨日2時間立体映画を2時間見なかった'),('wodrop','昨日2時間立体映画見なかった'),('suru','昨日2時間確認しなかった')]:
 reset();ack=post(text);chk(name+'-fallback',ack.startswith('すみません'));chk(name+'-empty',empty())
corrs=[('negcorr','昨日2時間立体映画を見なかった','いや、3時間立体映画を見なかった','fallback',['昨日立体映画を2時間見なかった']),('barecorr','昨日2時間立体映画を見なかった','いや、3時間だけ','fallback',['昨日立体映画を2時間見なかった']),('possame','昨日2時間立体映画を見た','いや、2時間立体映画を見なかった','ack',['昨日立体映画を2時間見なかった']),('posquant','昨日2時間立体映画を見た','いや、3時間立体映画を見なかった','fallback',['昨日立体映画を2時間見た']),('pospos','昨日2時間立体映画を見た','いや、3時間立体映画を見た','ack',['昨日立体映画を3時間見た'])]
for name,base,corr,mode,statexp in corrs:
 reset();post(base);ack=post(corr);chk(name+'-ack',ack=='はい。' if mode=='ack' else ack.startswith('すみません'));chk(name+'-state',srv.experience_index.get('立体映画')==statexp)
print('FAILS',fails)
server.shutdown()
