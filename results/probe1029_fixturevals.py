exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
srv.experience_index.clear();srv.memory_state=None
print('parse',[
 srv.parse_event_write('昨日7回確認した'),
 srv.parse_event_write('照合係と7回確認した'),
 srv.parse_event_write('昨日8回予約しました'),
 srv.parse_event_write('点検票確認した'),
 srv.parse_event_write('確認した'),
])
for x in ['昨日7回確認した','昨日7回確認した？','昨日確認した？','7回確認した？','確認の経験は？']:
 print(x,repr(post(x)),dict(srv.experience_index))
print('state',srv.experience_index.get('確認') == ['昨日7回確認した'] and '7回' not in srv.experience_index and all('7回を' not in event for events in srv.experience_index.values() if isinstance(events,list) for event in events))
server.shutdown()
