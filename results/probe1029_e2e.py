exec(open('results/probe1017.py').read().split('for write,qs in')[0])
def run(label,seq):
 srv.experience_index.clear();srv.memory_state=None
 print('---',label)
 for x in seq: print(repr(x),'=>',repr(post(x)))
 print('idx',dict(srv.experience_index))
run('quantity-add-intrans',['昨日泳いだ','いや、25メートル泳いだ','昨日25メートル泳いだ？','昨日泳いだ？'])
run('quantity-remove-intrans',['昨日25メートル泳いだ','いや、泳いだ','昨日泳いだ？','昨日25メートル泳いだ？'])
run('quantity-add-object',['昨日補修用紐を買った','いや、2メートル買った','昨日補修用紐を2メートル買った？','昨日補修用紐を買った？'])
run('count-correction',['昨日3回走った','いや、5回走った','昨日5回走った？','昨日3回走った？'])
server.shutdown()
