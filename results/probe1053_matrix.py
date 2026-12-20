exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
def one(base,c):
 srv.experience_index.clear();srv.knowledge_index.clear();post(base);print(base,'+',c,post(c),{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
for base,c in [
 ('昨日笑った','いや、2時間笑った'),
 ('昨日2時間笑った','いや、笑った'),
 ('昨日母と笑った','いや、2時間笑った'),
 ('昨日母と2時間笑った','いや、笑った'),
 ('昨日2時間笑った','いや、30分笑った'),
 ('昨日笑った','いや、昨日2時間笑った'),
 ('昨日笑った','いや、おととい2時間笑った'),
 ('昨日笑った','いや、2時間泣いた'),
 ('明日笑う予定','いや、2時間笑った'),
 ('昨日2時間笑った','いや、笑いました'),
 ('昨日二時間笑った','いや、笑った'),
 ('昨日２時間笑った','いや、笑った'),
]:one(base,c)
server.shutdown()
