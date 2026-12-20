exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
for text in ['昨日2時間確認した','昨日2時間見直した','昨日20メートル確認した','昨日3回確認した','昨日2時間確認しました']:
 srv.experience_index.clear();srv.knowledge_index.clear()
 print(repr(text),post(text),{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
server.shutdown()
