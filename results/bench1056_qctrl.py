exec(open('results/bench1050_target.py').read().split("post('こんにちは')")[0])
post('こんにちは')
def reset():
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
def measure_query(base,q,n=30):
 reset();post(base)
 values=[]
 for _ in range(n):
  srv.memory_state=None
  t=time.time();post(q);values.append(time.time()-t)
 values=values[5:]
 return round(sum(values)/len(values)*1000,1),round(min(values)*1000,1),round(max(values)*1000,1)
print('intransitive exact query',measure_query('昨日2時間笑った','昨日2時間笑った？'))
print('suru exact query',measure_query('昨日2時間確認した','昨日2時間確認した？'))
print('object exact query',measure_query('昨日映画を2時間見た','昨日映画を2時間見た？'))
print('suru bare query',measure_query('昨日2時間確認した','昨日確認した？'))
server.shutdown()
