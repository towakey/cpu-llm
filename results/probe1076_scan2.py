exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
# write-ack vs recall scan round 2: particles/adjuncts/purpose/time/quantity not covered before
cases = [
 ('昨日映画だけ見た','映画'),('昨日映画しか見なかった','映画'),
 ('昨日映画も見た','映画'),('昨日映画は見た','映画'),
 ('昨日映画こそ見た','映画'),('昨日映画さえ見た','映画'),
 ('昨日たくさん映画を見た','映画'),('昨日映画をたくさん見た','映画'),
 ('昨日少し泳いだ','泳ぎ'),('昨日かなり走った','走り'),
 ('昨日ずっと泳いだ','泳ぎ'),('昨日急いで走った','走り'),
 ('昨日初めて映画を見た','映画'),('昨日また映画を見た','映画'),
 ('昨日もう一度映画を見た','映画'),('昨日たぶん映画を見た','映画'),
 ('昨日映画を見ようとした','映画'),('昨日映画を見ようと思った','映画'),
 ('昨日映画を見たかった','映画'),('昨日映画を見たがっていた','映画'),
 ('昨日映画を見始めた','映画'),('昨日映画を見終わった','映画'),
 ('昨日映画を見続けた','映画'),('昨日映画を見直した','映画'),
 ('昨日泳ぎに行った','泳ぎ'),('昨日買い物に行った','買い物'),
 ('昨日映画を見るため計測館に行った','計測館'),
 ('昨日計測館に行って映画を見た','計測館'),
 ('昨日計測館で映画を見た','計測館'),('昨日計測館で泳いだ','計測館'),
 ('昨日家で映画を見た','家'),('昨日10時に映画を見た','映画'),
 ('昨日夕方映画を見た','映画'),('昨日夜映画を見た','映画'),
 ('昨日映画を見て寝た','映画'),('昨日映画を見た後泳いだ','泳ぎ'),
 ('昨日速く走った','走り'),('昨日ゆっくり泳いだ','泳ぎ'),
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
