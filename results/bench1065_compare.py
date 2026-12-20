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
def measure_corr(base,correction,n=30):
 values=[]
 for _ in range(n):
  reset();post(base);srv.memory_state=None
  t=time.time();post(correction);values.append(time.time()-t)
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
print('neg suru bare write ms',measure_write('昨日確認しなかった'),'n 30 warm5')
print('neg suru companion write ms',measure_write('昨日母と確認しなかった'),'n 30 warm5')
print('pos object write ms',measure_write('昨日映画を見た'),'n 30 warm5')
print('neg suru correction ms',measure_corr('昨日2時間確認しなかった','いや、3時間確認しなかった'),'n 30 warm5')
print('neg suru addition ms',measure_corr('昨日確認しなかった','いや、3時間確認しなかった'),'n 30 warm5')
print('neg exact query ms',measure_query('昨日母と確認しなかった','昨日母と確認しなかった？'),'n 30 warm5')
print('pos recall query ms',measure_query('昨日映画を見た','映画の経験は？'),'n 30 warm5')
server.shutdown()
