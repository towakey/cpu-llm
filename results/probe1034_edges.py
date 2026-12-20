exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for x,q in [('昨日２回走った？','走りの経験は？'),('昨日２回確認しなかった','確認の経験は？'),('昨日２回走らなかった','走りの経験は？'),('０回走った','走りの経験は？'),('２回やりました','走りの経験は？'),('２回点検票確認した','点検票の経験は？')]:
 srv.experience_index.clear();srv.memory_state=None
 print(repr(x),'parse',srv.parse_event_write(x),'post',repr(post(x)),'idx',dict(srv.experience_index),'q',repr(post(q)))
server.shutdown()
