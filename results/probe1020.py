exec(open('results/probe1017.py').read().split('for write,qs in')[0])
for x in [
 '昨日泳いでこなかった','昨日泳いでこなかった？','昨日泳がなかった？','昨日泳いだ？',
 '明日泳いでくる','明日泳いできますか？','明日泳いでくる？','明日泳ぐ？',
 '昨日プールで泳いでこなかった','昨日プールで泳いでこなかった？',
 '昨日25メートル泳いでこなかった','昨日25メートル泳いでこなかった？',
]:print(repr(x),'=>',repr(post(x)))
print('idx',dict(srv.experience_index))
server.shutdown()
