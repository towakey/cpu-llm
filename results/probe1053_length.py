exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
for base,c in [('昨日泳いだ','いや、25メートル泳いだ'),('昨日25メートル泳いだ','いや、泳いだ'),('昨日泳いだ','いや、二十メートル泳いだ'),('昨日泳いだ','いや、２５メートル泳いだ')]:
 srv.experience_index.clear();srv.knowledge_index.clear();post(base);print(base,'+',c,post(c),{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
server.shutdown()
