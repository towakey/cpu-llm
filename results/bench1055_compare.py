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
 ('movement quantity addition','昨日測光所に行った','いや、2時間測光所に行った'),
 ('movement quantity removal','昨日2時間測光所に行った','いや、測光所に行った'),
 ('movement replacement control','昨日2時間測光所に行った','いや、3時間測光所に行った'),
 ('movement noncontrol','昨日測光所に行った','いや、2時間測光所へ行った'),
]:
 print(name,'ms avg/min/max',measure(base,correction),'n 20')
server.shutdown()
