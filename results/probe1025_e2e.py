exec(open('results/probe1017.py').read().split('for write,qs in')[0])
seq=[
 '昨日25メートル泳がなかった','いや、50メートル泳がなかった','昨日50メートル泳がなかった？','昨日25メートル泳がなかった？','昨日泳がなかった？',
]
for x in seq: print(repr(x),'=>',repr(post(x)))
print('idx',dict(srv.experience_index))
print('parsecorr full',srv.parse_event_correction('いや、50メートル泳がなかった'))
print('parsecorr bare',srv.parse_event_correction('いや、50メートルだけ'))
srv.experience_index.clear();srv.memory_state=None
seq=[
 '昨日25メートル泳がなかった','いや、50メートルだけ','昨日50メートル泳がなかった？','昨日25メートル泳がなかった？',
]
for x in seq: print('bare',repr(x),'=>',repr(post(x)))
print('idxbare',dict(srv.experience_index))
server.shutdown()
