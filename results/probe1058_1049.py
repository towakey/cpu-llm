exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
srv.experience_index.clear();srv.knowledge_index.clear()
ack=post('昨日2時間立体映画を見なかった')
print('write',ack,{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
for q in ['昨日2時間立体映画を見なかった？','昨日立体映画を見た？','昨日2時間立体映画を見た？','立体映画の経験は？']:
 print('q',repr(q),post(q))
print('parse',srv.parse_event_write('昨日2時間立体映画を見なかった'))
server.shutdown()
