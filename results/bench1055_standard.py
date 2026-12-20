exec(open('results/bench1050_target.py').read().split("post('こんにちは')")[0])
post('こんにちは')
def reset():
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
def measure_write(text,n=20):
 values=[]
 for _ in range(n):
  reset()
  t=time.time();post(text);values.append(time.time()-t)
 return round(sum(values)/len(values)*1000,1)
def measure_query(base,q,n=20):
 reset();post(base);srv.memory_state=None
 values=[]
 for _ in range(n):
  srv.memory_state=None
  t=time.time();post(q);values.append(time.time()-t)
 return round(sum(values)/len(values)*1000,1)
print('standard write avg ms',measure_write('昨日測光所に行った'))
print('standard query avg ms',measure_query('昨日測光所に行った','昨日測光所に行った？'))
server.shutdown()
