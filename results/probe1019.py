exec(open('results/probe1017.py').read().split('for write,qs in')[0])
for write,qs in [
('昨日パンを買ってきませんでした',['昨日パンを買ってきませんでしたか？','昨日パンを買ってこなかった？','昨日パン買わなかった？','昨日パン買った？']),
('昨日本を読んできませんでした',['昨日本を読んできませんでしたか？','昨日本読まなかった？','昨日本読んだ？']),
('明日パンを買ってきます',['明日パンを買ってきますか？','明日パンを買ってくる？','明日パン買いますか？','明日パン買う？']),
('明日パンを買ってくる',['明日パンを買ってきますか？','明日パンを買ってくる？','明日パン買いますか？','明日パン買う？']),
('明日本を読んできます',['明日本を読んできますか？','明日本読みますか？','明日本読む？']),
]:
 srv.experience_index.clear();srv.memory_state=None
 print('write',write,repr(post(write)),srv.experience_index)
 for q in qs:print('q',q,repr(post(q)))
server.shutdown()
