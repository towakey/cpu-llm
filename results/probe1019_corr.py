exec(open('results/probe1017.py').read().split('for write,qs in')[0])
print('write',repr(post('昨日パンを買ってきませんでした')),srv.experience_index.get('パン'))
for corr in ['いや、買ってきた','いや、買った','いや、パンを買ってきた','いや、パンを買った']:
 srv.experience_index.clear();srv.memory_state=None
 post('昨日パンを買ってきませんでした')
 print(corr,repr(post(corr)),srv.experience_index.get('パン'))
server.shutdown()
