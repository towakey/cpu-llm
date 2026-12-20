exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
def one(base,c):
 srv.experience_index.clear();srv.knowledge_index.clear();post(base);print(repr(c),post(c),{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
for base,c in [
 ('昨日確認した','いや、2時間確認した'),
 ('昨日2時間確認した','いや、確認した'),
 ('昨日2時間確認した','いや、3時間確認した'),
 ('昨日確認した','いや、2時間確認しました'),
 ('昨日確認した','いや、昨日2時間確認した'),
 ('昨日確認した','いや、30分確認した'),
 ('昨日確認した','いや、２時間確認した'),
 ('昨日母と確認した','いや、2時間確認した'),
 ('昨日母と2時間確認した','いや、確認した'),
 ('昨日母と確認した','いや、父と2時間確認した'),
 ('昨日10時に確認した','いや、2時間確認した'),
 ('昨日確認した','いや、おととい2時間確認した'),
 ('昨日確認した','いや、2時間予約した'),
 ('昨日確認した','いや、3回確認した'),
 ('昨日3回確認した','いや、確認した'),
 ('昨日確認した','いや、十十時間確認した'),
 ('明日確認する予定','いや、2時間確認した'),
 ('昨日練習した','いや、20メートル練習した'),
 ('昨日20メートル練習した','いや、練習した'),
]:one(base,c)
print('q', end=' ')
srv.experience_index.clear();srv.knowledge_index.clear()
post('昨日確認した');post('いや、2時間確認した')
print(post('昨日確認した？'),post('昨日2時間確認した？'),post('昨日二時間確認した？'),post('確認の経験は？'))
server.shutdown()
