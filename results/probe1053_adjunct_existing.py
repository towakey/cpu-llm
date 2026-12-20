exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
for base,c in [
 ('昨日母と2時間笑った','いや、母と3時間笑った'),
 ('昨日母と2時間笑った','いや、3時間笑った'),
 ('昨日母と笑った','いや、母と2時間笑った'),
 ('昨日母と2時間笑った','いや、母と笑った'),
]:
 srv.experience_index.clear();srv.knowledge_index.clear();post(base);print(base,'+',c,post(c),{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
server.shutdown()
