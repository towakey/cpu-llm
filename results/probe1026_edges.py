exec(open('results/probe1017.py').read().split('for write,qs in')[0])
def run(label,seq):
 srv.experience_index.clear();srv.memory_state=None
 print('---',label)
 for x in seq: print(repr(x),'=>',repr(post(x)))
 print('idx',dict(srv.experience_index))
run('counter-explicit',['昨日補修紐を2個買った','いや、補修紐を3個買った','昨日補修紐を3個買った？'])
run('counter-objectless',['昨日補修紐を2個買った','いや、3個買った','昨日補修紐を2個買った？'])
run('adjunct',['昨日補修紐を母と2メートル買った','いや、3メートル買った','昨日補修紐を母と3メートル買った？'])
run('adjunct-input',['昨日補修紐を母と2メートル買った','いや、母と3メートル買った','昨日補修紐を母と3メートル買った？'])
run('adjunct-mismatch',['昨日補修紐を母と2メートル買った','いや、父と3メートル買った','昨日補修紐を母と2メートル買った？'])
run('negative-target',['昨日補修紐を2メートル買わなかった','いや、3メートル買った','昨日補修紐を2メートル買わなかった？'])
server.shutdown()
