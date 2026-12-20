exec(open('results/bench1050_target.py').read().split("post('こんにちは')")[0])
post('こんにちは')
def measure_pair(write,query,n=30):
 for _ in range(5):post(write);post(query)
 vals=[]
 for _ in range(n):
  srv.experience_index.clear();srv.knowledge_index.clear()
  post(write)
  t=time.time();post(query);vals.append(time.time()-t)
 vals=vals[5:]
 return round(sum(vals)/len(vals)*1000,1),round(min(vals)*1000,1),round(max(vals)*1000,1)
print('cross-unit query ms',measure_pair('昨日60分映画を見た','昨日1時間映画を見た？'),'n 30 warm5')
print('same-unit query ms',measure_pair('昨日60分映画を見た','昨日60分映画を見た？'),'n 30 warm5')
print('neg cross-unit query ms',measure_pair('昨日2時間確認しなかった','昨日120分確認しなかった？'),'n 30 warm5')
server.shutdown()
