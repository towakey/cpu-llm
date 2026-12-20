exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
checks=[]
def one(seq):
 srv.experience_index.clear();srv.memory_state=None
 return [post(x) for x in seq]
for seq in [
 ['昨日二十メートル泳いだ','昨日二十メートル泳いだ？','昨日20メートル泳いだ？','昨日泳いだ？','泳ぎの経験は？'],
 ['昨日二十メートル泳いだ','いや、二十五メートル泳いだ','泳ぎの経験は？'],
 ['昨日２０メートル泳いだ','昨日２０メートル泳いだ？','昨日20メートル泳いだ？','昨日二十メートル泳いだ？'],
 ['昨日測距紐を二十メートル買った','昨日測距紐を買った？','測距紐の経験は？'],
 ['昨日二十メートル測量塔に行った','昨日測量塔に行った？','測量塔の経験は？'],
 ['昨日二十メートル泳がなかった','昨日二十メートル泳がなかった？','昨日20メートル泳がなかった？','昨日泳がなかった？'],
 ['十十メートル泳いだ'],
 ['昨日十十メートル泳がなかった'],
 ['明日十十メートル泳ぐ'],
]:
 print('SEQ')
 for x,a in zip(seq,one(seq)):print(repr(x),repr(a))
 print(dict(srv.experience_index))
server.shutdown()
