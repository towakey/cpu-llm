exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
srv.experience_index.clear();srv.knowledge_index.clear()
post('昨日60分泳いだ')
for q in ['昨日1時間泳いだ？','昨日60分泳いだ？','昨日泳いだ？','泳ぎの経験は？']:
 print('60min mem:',repr(q),post(q))
srv.experience_index.clear();srv.knowledge_index.clear()
post('昨日1時間泳いだ')
for q in ['昨日60分泳いだ？','昨日1時間泳いだ？']:
 print('1h mem:',repr(q),post(q))
srv.experience_index.clear();srv.knowledge_index.clear()
post('昨日90分泳いだ')
for q in ['昨日1時間半泳いだ？','昨日90分泳いだ？']:
 print('90min mem:',repr(q),post(q))
srv.experience_index.clear();srv.knowledge_index.clear()
post('昨日1000メートル泳いだ')
for q in ['昨日1キロ泳いだ？','昨日1000メートル泳いだ？']:
 print('1000m mem:',repr(q),post(q))
srv.experience_index.clear();srv.knowledge_index.clear()
print('corr:', end=' ')
post('昨日60分泳いだ');print(post('いや、1時間泳いだ'),{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
server.shutdown()
