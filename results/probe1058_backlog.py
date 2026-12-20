exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
def one(text):
 srv.experience_index.clear();srv.knowledge_index.clear()
 print(repr(text),post(text),{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
for text in [
 '昨日2時間確認しなかった',
 '昨日2時間確認しませんでした',
 '昨日30分確認しなかった',
 '昨日2時間練習しなかった',
 '昨日20メートル確認しなかった',
]:one(text)
server.shutdown()
