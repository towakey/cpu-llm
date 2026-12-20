exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for initial,corr in [
 ('昨日母と20メートル確認した','いや、母と25メートル確認した'),
 ('昨日母と20メートル確認した','いや、父と25メートル確認した'),
 ('昨日母と20メートル確認した','いや、25メートル確認した'),
]:
 srv.experience_index.clear();srv.memory_state=None
 print(initial,corr)
 for x in [initial,corr,'確認の経験は？']:print(x,repr(post(x)))
 print(dict(srv.experience_index))
server.shutdown()
