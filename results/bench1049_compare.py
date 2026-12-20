exec(open('results/bench1049_target.py').read().split("post('こんにちは')")[0])
post('こんにちは')
def bench(label,write,query):
 writes=[];queries=[]
 for _ in range(20):
  srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
  t=time.time();post(write);writes.append(time.time()-t)
  srv.memory_state=None
  t=time.time();post(query);queries.append(time.time()-t)
 print(label,'write',round(sum(writes)/len(writes)*1000,1),'query',round(sum(queries)/len(queries)*1000,1),'qminmax',round(min(queries)*1000,1),round(max(queries)*1000,1))
bench('positive-quantity','昨日2時間立体映画を見た','昨日立体映画を2時間見た？')
bench('plain-negative','昨日立体映画を見なかった','昨日立体映画を見なかった？')
bench('negative-quantity','昨日2時間立体映画を見なかった','昨日立体映画を2時間見なかった？')
bench('positive-plain','昨日立体映画を見た','昨日立体映画を見た？')
server.shutdown()
