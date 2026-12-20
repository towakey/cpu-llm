exec(open('results/probe1017.py').read().split('for write,qs in')[0])
for x in [
 '昨日映画を見れた','昨日映画を見れた？','昨日映画を見た？','昨日映画見れた','昨日映画見れた？',
 '昨日泳げた','昨日泳げた？','昨日泳いだ？','昨日25メートル泳げた','昨日25メートル泳げた？',
 '昨日走れた','昨日走れた？','昨日走った？',
 '昨日漢字書けた','昨日漢字書けた？','昨日漢字書いた？',
 '昨日本が読めた','昨日本が読めた？',
]:
 print(repr(x),'=>',repr(post(x)),'parse',repr(srv.parse_event_write(x)))
print('idx',dict(srv.experience_index))
server.shutdown()
