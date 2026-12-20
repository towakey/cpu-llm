exec(open('results/probe1017.py').read().split('for write,qs in')[0])
for seq in [('昨日パン買った','昨日パン買ってきませんでした'),('昨日パン買ってきませんでした','昨日パン買った')]:
 srv.experience_index.clear();srv.memory_state=None
 print('seq')
 for x in seq:print(x,repr(post(x)),srv.experience_index.get('パン'))
server.shutdown()
