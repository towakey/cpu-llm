from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1122 zuni adjunct correction。'''
new='''#1123 redated subordinate extraction。`いや、おととい映画を見ずに寝た`のredateで表面は正しく
# 再構成されるのにphantom key`い映画`で索引されるcorruption——nagara/zuni extractionのcapture
# charsetはとを除外するためと含有時間語を跨げず、matchが単語途中から始まりpost-capture stripが
# 無力。time-stripped restで検索するよう修正。映画/寝/走り/音楽は確立済み。
import copy as _copy1123
game1123_saved_index = _copy1123.deepcopy(dict(srv.experience_index))
game1123_saved_knowledge = _copy1123.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見ずに寝た")
game1123_corr = post("いや、おととい映画を見ずに寝た")
game1123_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
game1123_surface = list(srv.experience_index.get("寝", []))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日走りながら音楽を聞いた")
game1123_nagara = post("いや、おととい走りながら音楽を聞いた")
game1123_nagara_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1123_saved_index)
srv.knowledge_index.update(game1123_saved_knowledge)
game1123_ok = all((
    game1123_corr == "はい。",
    game1123_keys == ["寝", "映画"],
    game1123_surface == ["おととい映画を見ずに寝た"],
    game1123_nagara == "はい。",
    game1123_nagara_keys == ["音楽", "走り"],
))
print("game1123_redated_subordinate_extraction_ok:", game1123_ok)

#1122 zuni adjunct correction。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1122_zuni_adjunct_correction_ok": game1122_ok,'''
new3='''    "game1123_redated_subordinate_extraction_ok": game1123_ok,
    "game1122_zuni_adjunct_correction_ok": game1122_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1123 inserted')
