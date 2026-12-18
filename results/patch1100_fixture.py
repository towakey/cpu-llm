from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1099 intransitive te-chain first-clause indexing。'''
new='''#1100 intransitive te-form coverage拡張。#1099のパターンで遊んで/働いて/踊って/歌って/笑って/泣いて/起きてを
# ACTIVITY_TE_ACTIONSに追加——いずれもEVENT_INTRANSITIVE_ACTION_TOPICSにpast form登録済みで
# stem共有が閉世界deterministic。遊び/働き/踊り/歌/寝/帰りは確立済み。
import copy as _copy1100
game1100_saved_index = _copy1100.deepcopy(dict(srv.experience_index))
game1100_saved_knowledge = _copy1100.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1100_write = post("昨日遊んで寝た")
game1100_keys = srv.experience_index.get("遊び") == ["昨日遊んで寝た"] and srv.experience_index.get("寝") == ["昨日遊んで寝た"]
game1100_recall = post("遊びの経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日働いて帰った")
game1100_work = srv.experience_index.get("働き") == ["昨日働いて帰った"] and srv.experience_index.get("帰り") == ["昨日働いて帰った"]
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日歌って踊った")
game1100_song = srv.experience_index.get("歌") == ["昨日歌って踊った"] and srv.experience_index.get("踊り") == ["昨日歌って踊った"]
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日遊んだ")
game1100_plain = srv.experience_index.get("遊び") == ["昨日遊んだ"]
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1100_saved_index)
srv.knowledge_index.update(game1100_saved_knowledge)
game1100_ok = all((
    game1100_keys, game1100_work, game1100_song, game1100_plain,
    game1100_recall == "昨日遊んで寝た。",
    game1100_write == "はい。",
))
print("game1100_intransitive_teform_coverage_ok:", game1100_ok)

#1099 intransitive te-chain first-clause indexing。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1099_intransitive_techain_indexing_ok": game1099_ok,'''
new3='''    "game1100_intransitive_teform_coverage_ok": game1100_ok,
    "game1099_intransitive_techain_indexing_ok": game1099_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1100 inserted')
