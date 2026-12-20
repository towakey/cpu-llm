exec(open('results/probe1017.py').read().split('for write,qs in')[0])
srv.experience_index.clear();srv.memory_state=None
srv.write_experience_event('確認','昨日5回確認した')
for q in ['昨日5回確認した？','昨日確認した？','5回確認した？','確認の経験は？']:
 print(repr(q),'=>',repr(post(q)))
print(dict(srv.experience_index))
server.shutdown()
