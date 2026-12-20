exec(open('results/probe1017.py').read().split('for write,qs in')[0])
for x in ['昨日泳いできませんでした']:
 print(repr(x),'=>',repr(post(x)))
 print('idx',dict(srv.experience_index))
server.shutdown()
