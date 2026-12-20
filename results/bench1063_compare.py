exec(open('results/bench1050_target.py').read().split("post('こんにちは')")[0])
post('こんにちは')
def reset():
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
def measure_write(w,n=30):
 values=[]
 for _ in range(n):
  reset()
  t=time.time();post(w);values.append(time.time()-t)
 values=values[5:]
 return round(sum(values)/len(values)*1000,1),round(min(values)*1000,1),round(max(values)*1000,1)
def measure_query(w,q,n=30):
 reset();post(w)
 values=[]
 for _ in range(n):
  srv.memory_state=None
  t=time.time();post(q);values.append(time.time()-t)
 values=values[5:]
 return round(sum(values)/len(values)*1000,1),round(min(values)*1000,1),round(max(values)*1000,1)
print('neg suru companion write ms',measure_write('昨日母と確認しなかった'),'n 30 warm5')
print('neg suru companion exact query ms',measure_query('昨日母と確認しなかった','昨日母と確認しなかった？'),'n 30 warm5')
print('neg suru bare write control ms',measure_write('昨日確認しなかった'),'n 30 warm5')
server.shutdown()
