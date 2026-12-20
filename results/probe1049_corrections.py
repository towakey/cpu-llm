exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
def corr(label,write,correction):
 srv.experience_index.clear();srv.knowledge_index.clear();w=post(write);c=post(correction);events={k:v for k,v in srv.experience_index.items() if not k.startswith('__')};print(label,w,c,events)
corr('neg-quantity','昨日2時間映画を見なかった','いや、3時間映画を見なかった')
corr('neg-bare','昨日2時間映画を見なかった','いや、3時間だけ')
corr('pos-same','昨日2時間映画を見た','いや、2時間映画を見なかった')
corr('pos-quantity','昨日2時間映画を見た','いや、3時間映画を見なかった')
corr('pos-pos','昨日2時間映画を見た','いや、3時間映画を見た')
server.shutdown()
