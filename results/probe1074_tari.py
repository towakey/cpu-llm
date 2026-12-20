exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
for mem,topic in [('昨日泳いだりした','泳ぎ'),('昨日走ったりした','走り'),('昨日映画を見たりした','映画'),('昨日泳いだり走ったりした','泳ぎ'),('昨日確認したりした','確認')]:
 srv.experience_index.clear();srv.knowledge_index.clear()
 ack=post(mem)
 keys={k:v for k,v in srv.experience_index.items() if not k.startswith('__')}
 print(mem,'ack:',ack[:8],'state:',keys)
 if keys:
  print('  q:',post(mem.replace('昨日','').replace('した','')+'た？' if False else f'{mem[2:-1]}？'),'| recall:',post(topic+'の経験は？'))
server.shutdown()
