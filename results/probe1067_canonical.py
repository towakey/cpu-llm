exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
for w in ['昨日2時間測時台に行った','昨日2時間測時台行った','2時間測時台に行った','昨日2時間測時台に行かなかった','昨日25メートル測時台に行った','昨日2時間車に乗った']:
 srv.experience_index.clear();srv.knowledge_index.clear()
 ack=post(w)
 print(repr(w),ack,{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
server.shutdown()
