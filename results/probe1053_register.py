exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
for base,c in [
 ('昨日2時間笑いました','いや、笑った'),('昨日2時間笑った','いや、笑いました'),('昨日笑いました','いや、2時間笑った'),('昨日笑った','いや、2時間笑いました')]:
 srv.experience_index.clear();srv.knowledge_index.clear();post(base);print(base,'+',c,post(c),{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
server.shutdown()
