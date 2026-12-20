exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv

def run(seq):
 srv.experience_index.clear();srv.memory_state=None
 out=[post(x) for x in seq]
 state=dict(srv.experience_index)
 return out,state
seqs={
'main':['昨日20メートル観測塔行った','昨日20メートル観測塔行った？','昨日20メートル観測塔に行った？','昨日観測塔行った？','観測塔の経験は？'],
'kanji':['昨日二十メートル観測塔行った','昨日20メートル観測塔行った？','観測塔の経験は？'],
'full':['昨日２０メートル観測塔行った','昨日20メートル観測塔行った？','観測塔の経験は？'],
'corr':['昨日20メートル観測塔行った','いや、25メートルだけ','観測塔の経験は？'],
'future':['明日20メートル測地塔行く','明日測地塔行く？','測地塔の経験は？'],
'neg':['昨日20メートル観測塔行かなかった'],
'mal':['十十メートル観測塔行った'],
}
for name,seq in seqs.items():
 out,state=run(seq);print(name,out,state)
print('parse',[
srv.parse_event_write('20メートル観測塔行った'),
srv.parse_event_write('昨日二十メートル観測塔行った'),
srv.parse_event_write('昨日２０メートル観測塔行った'),
srv.parse_event_write('明日20メートル測地塔行く'),
srv.parse_event_write('昨日20メートル観測塔行かなかった'),
srv.parse_event_write_discourse('十十メートル観測塔行った')])
server.shutdown()
