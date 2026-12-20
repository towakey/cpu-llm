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
for name,base,c in [
 ('removal target','昨日長編映画を2時間見た','いや、見た'),
 ('future noncontrol','明日長編映画を見る予定','いや、見た'),
 ('wrongtime control','昨日長編映画を2時間見た','いや、おととい見た'),
 ('intransitive removal control','昨日2時間笑った','いや、笑った'),
]:print(name,measure(base,c))
server.shutdown()
