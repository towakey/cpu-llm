exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for initial,corr,q in [
 ('昨日20メートル点検した','いや、25メートル点検した','点検の経験は？'),
 ('昨日20メートル確認した','いや、25メートル確認した','確認の経験は？'),
 ('昨日20メートル確認した','いや、25メートル確認しました','確認の経験は？'),
 ('昨日20メートル確認した','いや、昨日25メートル確認した','確認の経験は？'),
 ('昨日20メートル確認した','いや、25メートル予約した','確認の経験は？'),
 ('昨日20メートル確認した','いや、一昨日25メートル確認した','確認の経験は？'),
]:
 srv.experience_index.clear();srv.memory_state=None
 print('\n',initial,corr)
 for x in [initial,corr,q]:print(repr(x),'=>',repr(post(x)))
 print(dict(srv.experience_index))
server.shutdown()
