exec(open('results/probe1017.py').read().split('for write,qs in')[0])
def run(label,seq):
 srv.experience_index.clear();srv.memory_state=None
 print('---',label)
 for x in seq: print(repr(x),'=>',repr(post(x)))
 print('idx',dict(srv.experience_index))
run('negative-object-length-write',['昨日補修用紐を2メートル買わなかった','昨日補修用紐を2メートル買わなかった？','昨日補修用紐を買わなかった？'])
run('negative-object-length-correction',['昨日補修用紐を2メートル買わなかった','いや、3メートル買わなかった','昨日補修用紐を3メートル買わなかった？'])
run('negative-object-positive-correction',['昨日補修用紐を2メートル買わなかった','いや、3メートル買った','昨日補修用紐を3メートル買った？'])
run('negative-suru-quantity',['昨日配線確認を2時間しなかった','昨日配線確認を2時間しなかった？','昨日配線確認をしなかった？'])
server.shutdown()
