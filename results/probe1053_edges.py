exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
for base,c in [
 ('昨日3回笑った','いや、笑った'),
 ('昨日笑った','いや、25メートル笑った'),
 ('昨日25メートル笑った','いや、笑った'),
 ('昨日2時間笑った','いや、25メートル笑った'),
 ('昨日25メートル笑った','いや、2時間笑った'),
 ('昨日3回笑った','いや、2時間笑った'),
 ('昨日2時間笑った','いや、3回笑った'),
]:
 srv.experience_index.clear();srv.knowledge_index.clear();post(base);print(base,'+',c,post(c),{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
server.shutdown()
