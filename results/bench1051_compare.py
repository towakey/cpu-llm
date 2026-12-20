exec(open('results/bench1050_target.py').read().split("post('こんにちは')")[0])
post('こんにちは')
def reset():
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
def measure(base,correction,n=20):
 values=[]
 for _ in range(n):
  reset();post(base);srv.memory_state=None
  t=time.time();post(correction);values.append(time.time()-t)
 return round(sum(values)/len(values)*1000,1),round(min(values)*1000,1),round(max(values)*1000,1)
for name,base,correction in [
 ('object positive-to-negative','昨日2時間短篇映画を見た','いや、3時間見なかった'),
 ('object negative-negative control','昨日2時間短篇映画を見なかった','いや、3時間見なかった'),
 ('intransitive positive-to-negative control','昨日2時間困った','いや、3時間困らなかった'),
 ('object positive-positive control','昨日2時間短篇映画を見た','いや、3時間見た'),
]:
 print(name,'ms avg/min/max',measure(base,correction),'n 20')
server.shutdown()
