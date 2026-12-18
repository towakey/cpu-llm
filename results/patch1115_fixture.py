from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1114 chain-clause cancellation pairing。'''
new='''#1115 nagara correction boundary。`いや、ラジオを聞いた`/`いや、父と音楽を聞いた`がnagara surfaceで
# ack-without-effect。#1098のcharset corruptionはboundary anchor(#1107)で構造的に解消済み——
# ながらをclause境界として追加すればobject captureはmarkerを食わない。nagara main-clause objectは
# 位置に関わらずsurface primaryのためrekey条件拡張、multi-を guardもnagara単一を対応。
# zuniはnegated object semanticsで設計上除外維持。走り/音楽/ラジオ/母/父/映画は確立済み。
import copy as _copy1115
game1115_saved_index = _copy1115.deepcopy(dict(srv.experience_index))
game1115_saved_knowledge = _copy1115.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日走りながら音楽を聞いた")
game1115_obj = post("いや、ラジオを聞いた")
game1115_obj_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
game1115_obj_recall = post("ラジオの経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日走りながら母と音楽を聞いた")
game1115_adj = post("いや、父と音楽を聞いた")
game1115_adj_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
game1115_adj_surface = srv.experience_index.get("音楽")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1115_saved_index)
srv.knowledge_index.update(game1115_saved_knowledge)
game1115_ok = all((
    game1115_obj == "はい。",
    game1115_obj_keys == ["ラジオ", "走り"],
    game1115_obj_recall == "昨日走りながらラジオを聞いた。",
    game1115_adj == "はい。",
    game1115_adj_keys == ["父", "音楽", "走り"],
    game1115_adj_surface == ["昨日走りながら音楽を父と聞いた"],
))
print("game1115_nagara_correction_ok:", game1115_ok)

#1114 chain-clause cancellation pairing。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1114_chain_cancellation_pairing_ok": game1114_ok,'''
new3='''    "game1115_nagara_correction_ok": game1115_ok,
    "game1114_chain_cancellation_pairing_ok": game1114_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1115 inserted')
