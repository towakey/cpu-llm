exec(open('results/probe1017.py').read().split('for write,qs in')[0])
for write,qs in [
('昨日パンを買ってきました',['昨日パンを買ってきましたか？','昨日パンを買いましたか？','昨日パン買った？','パン買った？']),
('昨日パン買ってきました',['昨日パン買ってきましたか？','昨日パン買った？']),
('昨日本を読んできました',['昨日本を読んできましたか？','昨日本を読みましたか？','昨日本読んだ？']),
('昨日手紙を書いてきました',['昨日手紙を書いてきましたか？','昨日手紙を書きましたか？','昨日手紙書いた？']),
('昨日水を泳いできました',['昨日水を泳いできましたか？','昨日水を泳ぎましたか？','昨日水泳いだ？']),
('昨日話をしてきました',['昨日話をしてきましたか？','昨日話をしましたか？','昨日話した？']),
]:
 srv.experience_index.clear();srv.memory_state=None
 print('write',write,repr(post(write)),srv.experience_index)
 for q in qs:print('q',q,repr(post(q)))
server.shutdown()
