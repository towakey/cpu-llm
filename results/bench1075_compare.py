exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
import time
def timed(inp,n=30,warm=5):
 times=[]
 for i in range(n+warm):
  srv.experience_index.clear();srv.knowledge_index.clear()
  t0=time.perf_counter();post(inp);times.append(time.perf_counter()-t0)
 times=times[warm:]
 return round(sum(times)/len(times)*1000,2)
print('purpose write ms:',timed('昨日映画を見に計測館に行った'))
print('plain object write ms:',timed('昨日映画を見た'))
print('dest query ms:',timed('昨日計測館に行った？'))
print('plain query ms:',timed('昨日映画を見た？'))
server.shutdown()
