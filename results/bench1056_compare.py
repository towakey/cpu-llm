exec(open('results/bench1050_target.py').read().split("post('こんにちは')")[0])
post('こんにちは')
def reset():
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
def measure_write(text,n=20):
 values=[]
 for _ in range(n):
  reset()
  t=time.time();post(text);values.append(time.time()-t)
 return round(sum(values)/len(values)*1000,1),round(min(values)*1000,1),round(max(values)*1000,1)
def measure_query(base,q,n=20):
 reset();post(base);srv.memory_state=None
 values=[]
 for _ in range(n):
  srv.memory_state=None
  t=time.time();post(q);values.append(time.time()-t)
 return round(sum(values)/len(values)*1000,1),round(min(values)*1000,1),round(max(values)*1000,1)
print('duration suru write ms avg/min/max',measure_write('昨日2時間確認した'))
print('standard write ms avg/min/max',measure_write('昨日確認した'))
print('standard query ms avg/min/max',measure_query('昨日2時間確認した','昨日2時間確認した？'))
server.shutdown()
