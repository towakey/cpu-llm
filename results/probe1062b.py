exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
def one(base,c):
 srv.experience_index.clear();srv.knowledge_index.clear();post(base);print(repr(c),post(c),{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
for base,c in [
 ('昨日10時に確認しなかった','いや、3時間確認しなかった'),
 ('昨日母と泳がなかった','いや、3時間泳がなかった'),
 ('昨日母と泳がなかった','いや、母と3時間泳がなかった'),
 ('昨日母と泳がなかった','いや、父と3時間泳がなかった'),
 ('昨日10時に測時台行かなかった','いや、3時間測時台行かなかった'),
 ('昨日母と測時台行かなかった','いや、3時間測時台行かなかった'),
 ('昨日10時に映画を見なかった','いや、3時間映画を見なかった'),
 ('昨日母と映画を見なかった','いや、3時間映画を見なかった'),
]:one(base,c)
server.shutdown()
