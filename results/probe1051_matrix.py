exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
def scenario(base,corrections):
 print('BASE',base)
 for c in corrections:
  srv.experience_index.clear();srv.knowledge_index.clear();post(base);ack=post(c)
  print(c,ack,{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
base='昨日2時間記録映画を見た'
scenario(base,[
 'いや、3時間記録映画を見なかった','いや、記録映画を3時間見なかった','いや、3時間見なかった','いや、3時間だけ',
 'いや、2時間記録映画を見なかった','いや、2時間見なかった','いや、昨日3時間見なかった','いや、おととい3時間見なかった',
 'いや、30分見なかった','いや、３時間見なかった','いや、3時間見ませんでした',
 'いや、30メートル見なかった','いや、3回見なかった','いや、十十時間見なかった','いや、3時間売らなかった'
])
scenario('昨日母と2時間記録映画を見た',['いや、母と3時間見なかった','いや、3時間見なかった','いや、父と3時間見なかった'])
scenario('昨日10時に2時間記録映画を見た',['いや、3時間見なかった'])
scenario('明日2時間記録映画を見る予定',['いや、3時間見なかった'])
server.shutdown()
