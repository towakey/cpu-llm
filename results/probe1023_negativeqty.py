exec(open('results/probe1017.py').read().split('for write,qs in')[0])
for x in ['昨日25メートル泳がなかった','昨日25メートル泳がなかった？','昨日泳がなかった？','泳がなかった？','昨日泳いだ？','25メートル泳がなかった？']:
 print(repr(x),'=>',repr(post(x)))
print('idx',dict(srv.experience_index))
server.shutdown()
