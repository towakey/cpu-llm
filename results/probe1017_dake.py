exec(open('results/probe1017.py').read().split('for write,qs in')[0])
print('write',repr(post('昨日映画だけ見た')),srv.experience_index)
for q in ['昨日映画だけ見た？','昨日映画見た？','映画だけ見た？']:
 print(q,repr(post(q)))
print('future write',repr(post('明日映画だけ見る')),srv.experience_index)
for q in ['明日映画だけ見る？','明日映画見る？']:
 print(q,repr(post(q)))
server.shutdown()
