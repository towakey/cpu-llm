exec(open('results/probe1017.py').read().split('for write,qs in')[0])
def run(label,seq):
 srv.experience_index.clear();srv.memory_state=None
 print('---',label)
 for x in seq: print(repr(x),'=>',repr(post(x)))
 print('idx',dict(srv.experience_index))
run('full-action',['昨日補修紐を2メートル買った','いや、3メートル買った','昨日補修紐を3メートル買った？','昨日補修紐を2メートル買った？'])
run('explicit-object',['昨日補修紐を2メートル買った','いや、補修紐を3メートル買った','昨日補修紐を3メートル買った？','昨日補修紐を2メートル買った？'])
run('bare',['昨日補修紐を2メートル買った','いや、3メートルだけ','昨日補修紐を3メートル買った？'])
run('wrong-action',['昨日補修紐を2メートル買った','いや、3メートル売った','昨日補修紐を2メートル買った？'])
run('wrong-time',['昨日補修紐を2メートル買った','いや、一昨日3メートル買った','昨日補修紐を2メートル買った？'])
server.shutdown()
