exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv

def run(initial,corr,recall):
 srv.experience_index.clear()
 post(initial);a=post(corr);r=post(recall);return a,r,dict(srv.experience_index)
for name,initial,corr,recall in [
 ('intrans','昨日3回走った','いや、5回した','走りの経験は？'),
 ('suru','昨日3回照合暗記した','いや、5回しました','照合暗記の経験は？'),
 ('object','昨日3回陶器皿を割った','いや、5回した','陶器皿の経験は？'),
 ('movement','昨日3回観測館に行った','いや、5回した','観測館の経験は？'),
 ('time','昨日3回走った','いや、昨日5回した','走りの経験は？'),
]:print(name,run(initial,corr,recall))
srv.experience_index.clear();print('standalone',post('5回した'),dict(srv.experience_index))
server.shutdown()
