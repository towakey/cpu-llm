exec(open('results/probe1017.py').read().split('for write,qs in')[0])
for x in ['昨日補修紐を2メートル買った','いや、3メートルだけ','昨日補修紐を3メートル買った？','昨日補修紐買った？']:
 print(repr(x),'=>',repr(post(x)))
print('idx',dict(srv.experience_index))
server.shutdown()
