exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
def one(base,c):
 srv.experience_index.clear();srv.knowledge_index.clear();post(base);print(repr(c),post(c),{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
for base,c in [
 ('昨日確認した','いや、3時間確認しなかった'),
 ('昨日映画を見た','いや、3時間映画を見なかった'),
 ('昨日困った','いや、3時間困らなかった'),
 ('昨日確認しなかった','いや、3時間確認しなかった'),
 ('昨日映画を見なかった','いや、3時間映画を見なかった'),
 ('昨日困らなかった','いや、3時間困らなかった'),
]:one(base,c)
server.shutdown()
