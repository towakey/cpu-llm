exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
# scan round 3: occurrence/incoming/existence/transfer/adjunct variety not covered before
cases = [
 ('昨日母からメールが来た','メール'),('昨日母にメールを送った','メール'),
 ('昨日母にメールを送った','母'),('昨日友達から電話があった','電話'),
 ('昨日荷物が届いた','荷物'),('昨日返礼品が届いた','返礼品'),
 ('昨日雨が降った','雨'),('昨日雪が降った','雪'),
 ('昨日地震があった','地震'),('昨日事故があった','事故'),
 ('昨日計測館で事故があった','計測館'),('昨日計測館で事故があった','事故'),
 ('昨日会議があった','会議'),('昨日計測館で会議があった','計測館'),
 ('昨日映画を母と見た','映画'),('昨日母と映画を見た','母'),
 ('昨日映画を10時に見た','映画'),('昨日10時に映画を見た','映画'),
 ('昨日卵と牛乳を買った','卵'),('昨日卵と牛乳を買った','牛乳'),
 ('昨日卵と牛乳とパンを買った','パン'),
 ('昨日映画を見ながら食事した','映画'),('昨日音楽を聞きながら走った','音楽'),
 ('昨日走りながら音楽を聞いた','走り'),
 ('昨日映画を見ずに寝た','映画'),('昨日ご飯を食べずに寝た','ご飯'),
 ('昨日傘を持って行った','傘'),('昨日傘を忘れた','傘'),
 ('昨日子供を連れて計測館に行った','計測館'),('昨日子供を連れて計測館に行った','子供'),
 ('昨日計測館まで歩いた','計測館'),('昨日計測館から歩いた','計測館'),
 ('昨日計測館に母と行った','母'),('昨日母と計測館に行った','母'),
]
seen=set()
for mem,topic in cases:
 if (mem,topic) in seen: continue
 seen.add((mem,topic))
 srv.experience_index.clear();srv.knowledge_index.clear()
 ack=post(mem)
 recall=post(topic+'の経験は？') if ack.startswith('はい') else '-'
 keys=[k for k in srv.experience_index if not k.startswith('__')]
 lying = ack.startswith('はい') and 'まだ覚えていません' in recall
 flag='LYING!' if lying else ('reject' if not ack.startswith('はい') else 'ok')
 print(f'{flag:8}',mem,'/',topic,'| keys:',keys,'| recall:',recall[:22])
server.shutdown()
