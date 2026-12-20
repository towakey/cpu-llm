exec(open('results/probe1017.py').read().split('for write,qs in')[0])
for qty in ['25メートル','50メートル']:
 srv.experience_index.clear();srv.memory_state=None
 for x in ['昨日25メートル泳いだ',f'いや、{qty}泳がなかった','昨日25メートル泳いだ？',f'昨日{qty}泳がなかった？']:
  print(qty,repr(x),'=>',repr(post(x)))
 print('idx',dict(srv.experience_index))
server.shutdown()
