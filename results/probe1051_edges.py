exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
def one(base,c):
 srv.experience_index.clear();srv.knowledge_index.clear();post(base);print(base,'+',c,post(c),{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
for base,c in [
 ('昨日2時間短篇映画を見ました','いや、3時間見なかった'),
 ('昨日2時間短篇映画を見た','いや、3時間見ませんでした'),
 ('昨日短篇映画を見た','いや、3時間見なかった'),
 ('昨日短篇映画を見た','いや、3時間短篇映画を見なかった'),
 ('昨日2時間短篇映画を見た','いや、3時間立体映画を見なかった'),
 ('昨日母と2時間短篇映画を見た','いや、母と3時間短篇映画を見なかった'),
 ('昨日母と2時間短篇映画を見た','いや、短篇映画を母と3時間見なかった'),
 ('昨日10時に母と2時間短篇映画を見た','いや、3時間見なかった'),
 ('昨日短篇映画は2時間見た','いや、3時間見なかった'),
]:one(base,c)
server.shutdown()
