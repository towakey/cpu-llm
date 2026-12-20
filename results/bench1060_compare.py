exec(open('results/bench1050_target.py').read().split("post('こんにちは')")[0])
post('こんにちは')
def reset():
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
def measure(base,correction,n=30):
 values=[]
 for _ in range(n):
  reset();post(base);srv.memory_state=None
  t=time.time();post(correction);values.append(time.time()-t)
 values=values[5:]
 return round(sum(values)/len(values)*1000,1),round(min(values)*1000,1),round(max(values)*1000,1)
for name,base,correction in [
 ('neg suru inverse correction','昨日2時間確認しなかった','いや、3時間確認した'),
 ('neg object inverse control','昨日映画を2時間見なかった','いや、3時間映画を見た'),
]:
 print(name,'ms avg/min/max',measure(base,correction),'n 30 warm5')
server.shutdown()
