exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
def one(base,c):
 srv.experience_index.clear();srv.knowledge_index.clear();post(base);print(repr(c),post(c),{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
for base,c in [
 ('昨日確認した','いや、2時間確認した'),
 ('昨日2時間確認した','いや、確認した'),
 ('昨日母と確認した','いや、2時間確認した'),
 ('昨日確認した','いや、20メートル確認した'),
 ('昨日確認した','いや、2時間見直した'),
]:one(base,c)
print('q', end=' ')
srv.experience_index.clear();srv.knowledge_index.clear()
post('昨日確認した');post('いや、2時間確認した')
print(post('昨日確認した？'),post('確認の経験は？'))
server.shutdown()
