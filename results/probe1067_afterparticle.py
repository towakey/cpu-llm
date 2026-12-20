exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
def one(base,c):
 srv.experience_index.clear();srv.knowledge_index.clear();post(base);print(repr(c),post(c),{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
for base,c in [
 ('昨日測時台に行った','いや、測時台に2時間行った'),
 ('昨日測時台に行った','いや、2時間測時台に行った'),
 ('昨日2時間測時台に行った','いや、測時台に3時間行った'),
 ('昨日測時台に行った','いや、測時台2時間行った'),
]:
 one(base,c)
print('writes:')
for w in ['昨日測時台に2時間行った','昨日測時台2時間行った']:
 srv.experience_index.clear();srv.knowledge_index.clear()
 print(repr(w),post(w),{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
server.shutdown()
