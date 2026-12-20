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
 ('object quantity addition','昨日長編映画を見た','いや、2時間見た'),
 ('object quantity removal','昨日長編映画を2時間見た','いや、見た'),
 ('object explicit addition control','昨日長編映画を見た','いや、2時間長編映画を見た'),
 ('object replacement control','昨日長編映画を2時間見た','いや、3時間見た'),
]:
 print(name,'ms avg/min/max',measure(base,correction),'n 20')
server.shutdown()
