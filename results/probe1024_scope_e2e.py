exec(open('results/probe1017.py').read().split('for write,qs in')[0])
seq=[
 '昨日25メートル泳がなかった',
 '昨日25メートル泳いだ？','昨日50メートル泳いだ？','昨日50メートル泳がなかった？','25m泳がなかった？','25メートル泳がなかった？',
 'いや、25メートル泳いだ','昨日25メートル泳いだ？','昨日25メートル泳がなかった？'
]
for x in seq: print(repr(x),'=>',repr(post(x)))
print('idx',dict(srv.experience_index))
srv.experience_index.clear();srv.memory_state=None
seq2=['昨日泳がなかった','昨日25メートル泳いだ？','昨日25メートル泳がなかった？','昨日泳いだ？']
for x in seq2: print('plain',repr(x),'=>',repr(post(x)))
print('idxplain',dict(srv.experience_index))
server.shutdown()
