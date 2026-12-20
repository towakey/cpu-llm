exec(open('results/probe1017.py').read().split('for write,qs in')[0])
def run(label,seq):
 srv.experience_index.clear();srv.memory_state=None
 print('---',label)
 for x in seq: print(repr(x),'=>',repr(post(x)))
 print('idx',dict(srv.experience_index))
run('object-explicit',['昨日花瓶を3回割った','いや、花瓶を5回割った','花瓶の経験は？'])
run('object-prefix-write',['昨日3回花瓶を割った','昨日花瓶を3回割った？','花瓶の経験は？'])
run('movement-full',['昨日3回昆虫館に行った','いや、5回行った','昆虫館の経験は？'])
run('movement-explicit',['昨日3回昆虫館に行った','いや、昆虫館に5回行った','昆虫館の経験は？'])
run('polite-intrans',['昨日3回走りました','いや、5回走りました','走りの経験は？'])
run('explicit-time',['昨日3回走った','いや、昨日5回走った','走りの経験は？'])
run('wrong-time',['昨日3回走った','いや、一昨日5回走った','走りの経験は？'])
server.shutdown()
