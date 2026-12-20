exec(open('results/probe1017.py').read().split('for write,qs in')[0])
for write,qs in [
('昨日パン買ってきませんでした',['昨日パン買ってきませんでしたか？','昨日パン買ってこなかった？','昨日パン買わなかった？','昨日パン買った？']),
('明日古書読んできます',['明日古書読んできますか？','明日古書読んでくる？','明日古書読みますか？','明日古書読む？']),
]:
 srv.experience_index.clear();srv.memory_state=None
 print('write',write,repr(post(write)),srv.experience_index)
 for q in qs:print('q',q,repr(post(q)))
print('cancel')
srv.experience_index.clear();srv.memory_state=None
print('write',repr(post('明日古書読んでくる')),srv.experience_index.get('古書'))
print('cancel',repr(post('やっぱり明日古書読んでくるのやめた')),srv.experience_index.get('古書'))
print('q',repr(post('明日古書読んでくる？')))
server.shutdown()
