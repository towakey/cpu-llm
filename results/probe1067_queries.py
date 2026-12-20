exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
srv.experience_index.clear();srv.knowledge_index.clear()
post('昨日測時台に2時間行った')
for q in ['昨日2時間測時台に行った？','昨日測時台に行った？','測時台の経験は？','昨日測時台に2時間行った？']:
 print(repr(q),post(q))
server.shutdown()
