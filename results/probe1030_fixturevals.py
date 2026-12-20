exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv

def reset():srv.experience_index.clear();srv.memory_state=None
reset();post('昨日3回走った');vals={}
vals['intrans']=(post('いや、5回した'),post('走りの経験は？'),post('昨日5回走った？'),dict(srv.experience_index))
reset();post('昨日3回照合暗記した');vals['suru']=(post('いや、5回しました'),post('照合暗記の経験は？'),dict(srv.experience_index))
reset();post('昨日3回陶器皿を割った');vals['object']=(post('いや、5回した'),post('陶器皿の経験は？'),dict(srv.experience_index))
reset();post('昨日3回観測館に行った');vals['movement']=(post('いや、5回した'),post('観測館の経験は？'),dict(srv.experience_index))
reset();post('昨日3回走った');vals['time']=(post('いや、昨日5回した'),post('走りの経験は？'),dict(srv.experience_index))
reset();vals['standalone']=(post('5回した'),dict(srv.experience_index))
vals['parse']=[srv.parse_event_write(x) for x in ['5回した','昨日5回した','母と5回した','10回しました','５回した']]
vals['regex']=[bool(srv.BARE_COUNT_CORRECTION_RE.fullmatch(x)) for x in ['5回した','5回しました','5回だけ','3時間した']]
for k,v in vals.items():print(k,v)
server.shutdown()
