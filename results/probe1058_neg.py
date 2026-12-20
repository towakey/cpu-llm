exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
def one(text,qs=()):
 srv.experience_index.clear();srv.knowledge_index.clear()
 ack=post(text)
 print(repr(text),ack,{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
 for q in qs: print('  q',repr(q),post(q))
one('昨日確認しなかった',('昨日確認しなかった？','昨日確認した？','確認の経験は？'))
one('昨日2時間映画を見なかった',('昨日2時間映画を見なかった？',))
print('parse direct:')
for t in ['昨日確認しなかった','昨日2時間確認しなかった']:
 print(repr(t),srv.parse_event_write(t) if hasattr(srv,'parse_event_write') else '?')
server.shutdown()
