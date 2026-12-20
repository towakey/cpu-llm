exec(open('results/bench1050_target.py').read().split("post('こんにちは')")[0])
post('こんにちは')
def reset():
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
def measure_write(text,n=30):
 values=[]
 for _ in range(n):
  reset()
  t=time.time();post(text);values.append(time.time()-t)
 values=values[5:]
 return round(sum(values)/len(values)*1000,1),round(min(values)*1000,1),round(max(values)*1000,1)
def measure_query(base,q,n=30):
 reset();post(base)
 values=[]
 for _ in range(n):
  srv.memory_state=None
  t=time.time();post(q);values.append(time.time()-t)
 values=values[5:]
 return round(sum(values)/len(values)*1000,1),round(min(values)*1000,1),round(max(values)*1000,1)
print('neg duration suru write ms',measure_write('昨日2時間確認しなかった'))
print('neg bare suru write ms',measure_write('昨日確認しなかった'))
print('neg exact query ms',measure_query('昨日2時間確認しなかった','昨日2時間確認しなかった？'))
print('object neg exact query control ms',measure_query('昨日映画を2時間見なかった','昨日映画を2時間見なかった？'))
server.shutdown()
