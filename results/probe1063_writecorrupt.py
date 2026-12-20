exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
for w in ['昨日母と確認しなかった','昨日母と2時間確認しなかった','昨日確認しなかった','昨日母と練習しなかった','昨日10時に確認しなかった','昨日母と確認しませんでした','昨日父と確認しなかった']:
 srv.experience_index.clear();srv.knowledge_index.clear()
 print(repr(w),post(w),{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
server.shutdown()
