exec(open('results/bench1050_target.py').read().split("post('こんにちは')")[0])
post('こんにちは')
def measure_seq(writes,n=30):
 for _ in range(5):
  srv.experience_index.clear();srv.knowledge_index.clear()
  for w in writes:post(w)
 vals=[]
 for _ in range(n):
  srv.experience_index.clear();srv.knowledge_index.clear()
  post(writes[0])
  t=time.time();post(writes[1]);vals.append(time.time()-t)
 vals=vals[5:]
 return round(sum(vals)/len(vals)*1000,1),round(min(vals)*1000,1),round(max(vals)*1000,1)
print('count removal ms',measure_seq(['昨日3回走った','いや、走った']),'n 30 warm5')
print('count correction control ms',measure_seq(['昨日3回走った','いや、5回走った']),'n 30 warm5')
server.shutdown()
