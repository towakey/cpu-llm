exec(open('results/probe1017.py').read().split('for write,qs in')[0])
for verb in ['走って','歩いて','泳いで']:
 for x in [f'昨日{verb}こなかった',f'昨日{verb}こなかった？',f'昨日{verb}きませんでした',f'昨日{verb}きませんでしたか？',f'明日{verb}くる',f'明日{verb}くる？',f'明日{verb}きます',f'明日{verb}きますか？']:
  print(repr(x),'=>',repr(post(x)))
 print('idx',dict(srv.experience_index));srv.experience_index.clear()
server.shutdown()
