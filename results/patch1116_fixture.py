from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1115 nagara correction boundary。'''
new='''#1116 mid-chain cancellation fragment。3clause chainのmiddle clause cancellationが不通——
# greedy adjunct skipがte-form action`読んで`をnoun+で slot形状で誤食しfragment tail`手紙`を
# 照合、更にsplit_event_action_quantity自体もte-formをadjunct化する二重の構造。raw fragmentの
# direct first-char比較(matcher core leniencyと同一)で開通。映画/本/手紙/母は確立済み。
import copy as _copy1116
game1116_saved_index = _copy1116.deepcopy(dict(srv.experience_index))
game1116_saved_knowledge = _copy1116.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て本を読んで手紙を書いた")
game1116_mid = post("いや、本を読まなかった")
game1116_mid_surface = srv.experience_index.get("本")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て本を母と読んだ")
game1116_adj = post("いや、本を読まなかった")
game1116_adj_surface = srv.experience_index.get("本")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1116_saved_index)
srv.knowledge_index.update(game1116_saved_knowledge)
game1116_ok = all((
    game1116_mid == "はい。",
    game1116_mid_surface == ["昨日本を読まなかった"],
    game1116_adj == "はい。",
    game1116_adj_surface == ["昨日本を読まなかった"],
))
print("game1116_midchain_cancellation_ok:", game1116_ok)

#1115 nagara correction boundary。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1115_nagara_correction_ok": game1115_ok,'''
new3='''    "game1116_midchain_cancellation_ok": game1116_ok,
    "game1115_nagara_correction_ok": game1115_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1116 inserted')
