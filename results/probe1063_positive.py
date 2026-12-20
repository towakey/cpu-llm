exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
for w in ['昨日母と確認した','昨日母と予約した','昨日母と映画確認した','昨日こと確認しなかった']:
 srv.experience_index.clear();srv.knowledge_index.clear()
 print(repr(w),post(w),{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
server.shutdown()
