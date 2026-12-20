exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv

def reset():
 srv.experience_index.clear();srv.memory_state=None
for label,seq in {
'ni':['昨日20メートル観測塔行った','いや、25メートル観測塔行った','観測塔の経験は？'],
'explicit':['昨日20メートル観測塔に行った','いや、25メートル観測塔に行った','観測塔の経験は？'],
'cross':['昨日20メートル観測塔に行きました','いや、25メートル観測塔行った','観測塔の経験は？'],
'adj':['昨日母と20メートル観測塔行った','いや、母と25メートル観測塔行った','観測塔の経験は？'],
'wrongtime':['昨日20メートル観測塔行った','いや、今日25メートル観測塔行った','観測塔の経験は？'],
'wrongdest':['昨日20メートル観測塔行った','いや、25メートル測地塔行った','観測塔の経験は？','測地塔の経験は？'],
'duration':['昨日2時間観測塔行った','いや、3時間観測塔行った','観測塔の経験は？'],
'count':['昨日2回観測塔行った','いや、3回観測塔行った','観測塔の経験は？'],
}.items():
 reset();print(label,[post(x) for x in seq],dict(srv.experience_index))
print('parse inputs')
for x in ['25メートル観測塔行った','25メートル観測塔に行った','3時間観測塔行った','3回観測塔行った']:
 p=srv.parse_event_write(x);print(x,p,srv.movement_event_action_parts(*p) if p else None)
server.shutdown()
