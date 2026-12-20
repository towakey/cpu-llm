exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
def one(base,c):
 srv.experience_index.clear();srv.knowledge_index.clear();post(base);print(repr(c),post(c),{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
for base,c in [
 ('昨日2時間確認しなかった','いや、3時間確認した'),
 ('昨日2時間確認しなかった','いや、確認した'),
 ('昨日2時間確認しなかった','いや、3時間確認しました'),
 ('昨日2時間確認しなかった','いや、昨日3時間確認した'),
 ('昨日2時間確認しなかった','いや、3回確認した'),
 ('昨日2時間確認しなかった','いや、20メートル確認した'),
 ('昨日母と2時間確認しなかった','いや、3時間確認した'),
 ('昨日母と2時間確認しなかった','いや、母と3時間確認した'),
 ('昨日母と2時間確認しなかった','いや、父と3時間確認した'),
 ('昨日10時に2時間確認しなかった','いや、3時間確認した'),
 ('昨日2時間確認しなかった','いや、おととい3時間確認した'),
 ('昨日2時間確認しなかった','いや、3時間練習した'),
 ('昨日2時間練習しなかった','いや、3時間練習した'),
]:one(base,c)
print('q', end=' ')
srv.experience_index.clear();srv.knowledge_index.clear()
post('昨日2時間確認しなかった');post('いや、3時間確認した')
print(post('昨日3時間確認した？'),post('昨日2時間確認しなかった？'),post('昨日3時間確認しなかった？'),post('確認の経験は？'))
server.shutdown()
