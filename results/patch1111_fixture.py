from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1110 pure time correction restatement。'''
new='''#1111 zuni main-clause adjunct slot。`映画を見ずに母と寝た`でcompanionが主clause所属なのに
# ずに後にslotがなくwrite honest-None化していたcoverage gap。#1106 nagaraと同型のcanonical位置
# verbatim挿入。映画/母/寝は確立済み。
import copy as _copy1111
game1111_saved_index = _copy1111.deepcopy(dict(srv.experience_index))
game1111_saved_knowledge = _copy1111.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見ずに母と寝た")
game1111_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
game1111_mother = post("母の経験は？")
game1111_sleep = post("寝の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1111_saved_index)
srv.knowledge_index.update(game1111_saved_knowledge)
game1111_ok = all((
    game1111_keys == ["寝", "映画", "母"],
    game1111_mother == "昨日映画を見ずに母と寝た。",
    game1111_sleep == "昨日映画を見ずに母と寝た。",
))
print("game1111_zuni_mainadjunct_ok:", game1111_ok)

#1110 pure time correction restatement。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1110_time_correction_restatement_ok": game1110_ok,'''
new3='''    "game1111_zuni_mainadjunct_ok": game1111_ok,
    "game1110_time_correction_restatement_ok": game1110_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1111 inserted')
