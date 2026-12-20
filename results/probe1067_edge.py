exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
for w in ['昨日車に2時間乗った','昨日測時台に2時間行った','昨日母と測時台に2時間行った','明日測時台に2時間行く','昨日測時台に2時間行かなかった']:
 srv.experience_index.clear();srv.knowledge_index.clear()
 ack=post(w)
 q=post(w+'？') if not w.endswith('かなかった') else post('昨日測時台に2時間行かなかった？')
 print(repr(w),ack,{k:v for k,v in srv.experience_index.items() if not k.startswith('__')},'|q',q)
server.shutdown()
