exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
srv.experience_index.clear();srv.memory_state=None
post('昨日祖母と3回走った')
print('globals',srv.DISCOURSE_LAST_EVENT,srv.DISCOURSE_LAST_EVENTS,srv.DISCOURSE_WRITE_ADJACENT_EVENT)
for x in ['いや、母と5回した','いや、祖母と5回した','いや、昨日5回やった']:
 print(x,srv.parse_event_correction(x))
 rest=srv.normalize_event_text(x)
 print(' norm',rest,'time',srv.event_time_prefix(rest),'split',srv.split_event_action_quantity(rest[len(srv.event_time_prefix(rest)):]))
server.shutdown()
