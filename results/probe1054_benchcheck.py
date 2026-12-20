exec(open('results/bench1050_target.py').read().split("post('こんにちは')")[0])
post('こんにちは')
def reset():
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
for base,c in [('昨日長編映画を2時間見た','いや、見た'),('昨日長編映画を見た','いや、2時間見た')]:
 reset();post(base);srv.memory_state=None
 t=time.time();ack=post(c);dt=(time.time()-t)*1000
 print(base,c,ack,round(dt,1),{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
server.shutdown()
