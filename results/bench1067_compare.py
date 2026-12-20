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
print('after-particle write ms',measure_write('昨日測時台に2時間行った'),'n 30 warm5')
print('pre-particle control ms',measure_write('昨日2時間測時台に行った'),'n 30 warm5')
print('plain movement write ms',measure_write('昨日測時台に行った'),'n 30 warm5')
server.shutdown()
