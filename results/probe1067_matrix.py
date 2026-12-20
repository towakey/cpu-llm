exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
for w in ['昨日測時台に2時間行った','昨日母と測時台に2時間行った','昨日10時に測時台に2時間行った','昨日車に2時間乗った','昨日測時台に25メートル行った','昨日測時台に2時間行かなかった','明日測時台に2時間行く','昨日測時台に２時間行った','昨日測時台へ2時間行った','昨日測時台に30分行った','昨日測時台に2時間半行った']:
 srv.experience_index.clear();srv.knowledge_index.clear()
 ack=post(w)
 state={k:v for k,v in srv.experience_index.items() if not k.startswith('__')}
 print(repr(w),ack,state)
print('queries after write 昨日測時台に2時間行った:')
srv.experience_index.clear();srv.knowledge_index.clear()
post('昨日測時台に2時間行った')
for q in ['昨日2時間測時台に行った？','昨日2時間測時台行った？','測時台の経験は？','昨日測時台に行った？']:
 print(repr(q),post(q))
print('neg queries:')
srv.experience_index.clear();srv.knowledge_index.clear()
post('昨日測時台に2時間行かなかった')
for q in ['昨日2時間測時台に行かなかった？','測時台の経験は？']:
 print(repr(q),post(q))
print('correction:')
srv.experience_index.clear();srv.knowledge_index.clear()
post('昨日測時台に2時間行った')
print('いや、3時間行った',post('いや、3時間測時台に行った'),{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
server.shutdown()
