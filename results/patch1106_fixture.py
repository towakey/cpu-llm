from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1105 object multi-tari second-listing indexing。'''
new='''#1106 nagara main-clause adjunct slot。`走りながら家で音楽を聞いた`でobject charset(で/とを除外
# できない——list objectとvalid nounに必要)がadjunctをfake topic`家で音楽`に融合させwrite-ack
# corruption。particle終端adjunct sequence slot追加+canonical位置(第一を後)へverbatim移動。
# 走り/音楽/家/母は確立済み。
import copy as _copy1106
game1106_saved_index = _copy1106.deepcopy(dict(srv.experience_index))
game1106_saved_knowledge = _copy1106.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日走りながら家で音楽を聞いた")
game1106_place_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
game1106_place_recall = post("家の経験は？")
game1106_music_recall = post("音楽の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日走りながら母と音楽を聞いた")
game1106_comp_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
game1106_mother_recall = post("母の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1106_saved_index)
srv.knowledge_index.update(game1106_saved_knowledge)
game1106_ok = all((
    game1106_place_keys == ["音楽", "家", "走り"],
    game1106_place_recall == "昨日走りながら音楽を家で聞いた。",
    game1106_music_recall == "昨日走りながら音楽を家で聞いた。",
    game1106_comp_keys == ["母", "音楽", "走り"],
    game1106_mother_recall == "昨日走りながら音楽を母と聞いた。",
))
print("game1106_nagara_mainadjunct_ok:", game1106_ok)

#1105 object multi-tari second-listing indexing。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1105_multitari_indexing_ok": game1105_ok,'''
new3='''    "game1106_nagara_mainadjunct_ok": game1106_ok,
    "game1105_multitari_indexing_ok": game1105_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1106 inserted')
