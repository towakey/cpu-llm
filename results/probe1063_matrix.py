exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
for w in ['昨日母と確認しなかった','昨日母と予約しなかった','昨日母と確認しませんでした','昨日父と確認しなかった','昨日母と練習しなかった','昨日母と注文しなかった','昨日母と映画確認しなかった','昨日映画確認しなかった','昨日母と2時間確認しなかった']:
 srv.experience_index.clear();srv.knowledge_index.clear()
 ack=post(w)
 q=post(w+'？')
 print(repr(w),ack,{k:v for k,v in srv.experience_index.items() if not k.startswith('__')},'|q',q)
server.shutdown()
