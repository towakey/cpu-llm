exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
def one(base,c):
 srv.experience_index.clear();srv.knowledge_index.clear();post(base);print(base,'+',c,post(c),{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
for base,c in [
 ('昨日測光所に行った','いや、2時間測光所に行った'),
 ('昨日2時間測光所に行った','いや、測光所に行った'),
 ('昨日測光所に行った','いや、測光所に2時間行った'),
 ('昨日測光所に行った','いや、2時間行った'),
 ('昨日2時間測光所に行った','いや、行った'),
 ('昨日母と測光所に行った','いや、2時間測光所に行った'),
 ('昨日母と2時間測光所に行った','いや、測光所に行った'),
 ('昨日測光所に行った','いや、2時間測光所へ行った'),
]:one(base,c)
server.shutdown()
