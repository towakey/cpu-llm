exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for corr in ['いや、25メートル点検した','いや、25メートルだけ','いや、25メートル確認した']:
 srv.experience_index.clear();srv.memory_state=None
 print('corr',corr)
 for x in ['昨日20メートル点検した',corr,'点検の経験は？']:
  print(repr(x),'=>',repr(post(x)))
 print(dict(srv.experience_index))
server.shutdown()
