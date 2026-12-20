exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
def one(base,c):
 srv.experience_index.clear();srv.knowledge_index.clear();post(base);print(repr(c),post(c),{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
for base,c in [
 ('昨日映画を見なかった','いや、3時間見なかった'),
 ('昨日映画を見た','いや、3時間見なかった'),
 ('昨日母と映画を見なかった','いや、3時間見なかった'),
 ('昨日10時に映画を見なかった','いや、3時間見なかった'),
 ('昨日映画を見なかった','いや、30分見なかった'),
 ('昨日映画を見なかった','いや、昨日3時間見なかった'),
 ('昨日映画を見なかった','いや、おととい3時間見なかった'),
 ('昨日映画を見なかった','いや、3時間読まなかった'),
 ('昨日映画を見なかった','いや、3回見なかった'),
 ('昨日映画を見なかった','いや、十十時間見なかった'),
 ('昨日映画を見なかった','いや、3時間困らなかった'),
 ('昨日2時間映画を見なかった','いや、3時間見なかった'),
]:one(base,c)
server.shutdown()
