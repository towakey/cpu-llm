from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='movement_chain_rejected = all(srv.parse_event_write(text) is None for text in ("昨日カフェに行ってコーヒーを飲んだ", "昨日駅に行って切符を買った"))'
new='''# #1077でmovement-first object chainの真のmulti-event parse開通: reject pinは意図的flip(#1043 precedent)
movement_chain_parsed = all(srv.parse_event_write(text) is not None for text in ("昨日カフェに行ってコーヒーを飲んだ", "昨日駅に行って切符を買った"))'''
assert s.count(old)==1
s=s.replace(old,new,1)
old2='    "movement_chain_rejected": movement_chain_rejected,'
new2='    "movement_chain_parsed": movement_chain_parsed,'
assert s.count(old2)==1
s=s.replace(old2,new2,1)
p.write_text(s)
print('pin flipped')
