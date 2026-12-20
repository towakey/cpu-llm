exec(open('results/probe1017.py').read().split('for write,qs in')[0])
for x in ['昨日泳いできませんでした','昨日遊んできませんでした','昨日読んできませんでした','昨日泳いでいきませんでした','昨日勉強してきませんでした']:
 print(repr(x),'=>',repr(post(x)),dict(srv.experience_index));srv.experience_index.clear()
server.shutdown()
