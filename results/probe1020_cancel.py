exec(open('results/probe1017.py').read().split('for write,qs in')[0])
for x in ['明日泳いでくる','やっぱり明日泳いでくるのやめた','明日泳いでくる？','やっぱり明日泳いでくるのやめた']:
 print(repr(x),'=>',repr(post(x)),dict(srv.experience_index))
server.shutdown()
