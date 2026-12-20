exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
def one(base,c):
 srv.experience_index.clear();srv.knowledge_index.clear();post(base);print(base,'+',c,post(c),{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
for base,c in [
 ('昨日泳いだ','いや、25メートル泳いだ'),
 ('昨日25メートル泳いだ','いや、泳いだ'),
 ('昨日2時間困った','いや、困った'),
 ('昨日困った','いや、2時間困った'),
 ('昨日映画を見た','いや、2時間映画を見た'),
 ('昨日2時間映画を見た','いや、映画を見た'),
 ('昨日病院に行った','いや、2時間病院に行った'),
 ('昨日2時間病院に行った','いや、病院に行った'),
]:one(base,c)
server.shutdown()
