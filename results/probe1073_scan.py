exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
# write-ack vs recall reachability scan: ack はいなのに recall が否定すれば lying candidate
cases = [
 ('昨日映画を2回見た','映画'),('昨日2回映画を見た','映画'),
 ('昨日計測館に行ってきた','計測館'),('昨日3回計測館に行ってきた','計測館'),
 ('昨日映画を見に計測館に行った','計測館'),
 ('昨日母と3回映画を見た','映画'),('昨日10時に3回映画を見た','映画'),
 ('昨日2時間3回映画を見た','映画'),
 ('昨日3回2時間泳いだ','泳ぎ'),('昨日2時間泳いだ','泳ぎ'),
 ('昨日たくさん映画を見た','映画'),('昨日映画をたくさん見た','映画'),
 ('昨日少し泳いだ','泳ぎ'),('昨日かなり走った','走り'),
 ('昨日映画を見たりした','映画'),('昨日泳いだりした','泳ぎ'),
 ('昨日映画だけ見た','映画'),('昨日映画しか見なかった','映画'),
 ('昨日映画も見た','映画'),('昨日映画は見た','映画'),
 ('昨日映画こそ見た','映画'),('昨日映画さえ見た','映画'),
 ('昨日2時間確認した','確認'),('昨日確認を3回した','確認'),
 ('昨日3回確認をした','確認'),('昨日確認3回した','確認'),
]
for mem,topic in cases:
 srv.experience_index.clear();srv.knowledge_index.clear()
 ack=post(mem)
 recall=post(topic+'の経験は？') if ack.startswith('はい') else '-'
 keys=[k for k in srv.experience_index if not k.startswith('__')]
 lying = ack.startswith('はい') and 'まだ覚えていません' in recall
 flag='LYING!' if lying else ('reject' if not ack.startswith('はい') else 'ok')
 print(f'{flag:8}',mem,'| keys:',keys,'| recall:',recall[:24])
server.shutdown()
