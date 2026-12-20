exec(open('results/probe1017.py').read().split('for write,qs in')[0])
def run(label,seq):
 srv.experience_index.clear();srv.memory_state=None
 print('---',label)
 for x in seq: print(repr(x),'=>',repr(post(x)))
 print('idx',dict(srv.experience_index))
run('existing-count-correction',['昨日3回走った','いや、昨日走ったのは5回だけ','昨日5回走った？','昨日3回走った？','昨日走った？','走りの経験は？'])
run('full-count-correction',['昨日3回走った','いや、5回走った','昨日5回走った？','昨日3回走った？','昨日走った？','走りの経験は？'])
run('bare-count-correction',['昨日3回走った','いや、5回だけ','昨日5回走った？','昨日3回走った？','走りの経験は？'])
run('object-full',['昨日3回花瓶を割った','いや、5回割った','昨日花瓶を5回割った？','昨日花瓶を3回割った？','花瓶の経験は？'])
run('suru-full',['昨日3回暗記した','いや、5回暗記した','昨日5回暗記した？','昨日3回暗記した？','暗記の経験は？'])
server.shutdown()
