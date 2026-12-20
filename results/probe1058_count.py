exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
def one(base,c):
 srv.experience_index.clear();srv.knowledge_index.clear();post(base);print(repr(c),post(c),{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
for base,c in [
 ('昨日映画を見た','いや、3回見た'),
 ('昨日3回映画を見た','いや、見た'),
 ('昨日笑った','いや、3回笑った'),
 ('昨日3回笑った','いや、笑った'),
 ('昨日確認した','いや、3回確認した'),
 ('昨日3回映画を見た','いや、5回見た'),
 ('昨日映画を3回見た','いや、5回見た'),
]:one(base,c)
server.shutdown()
