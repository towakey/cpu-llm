from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1066 objectless negative input inheritance。`いや、3時間見なかった` が bare object targetの'''
assert s.count(marker)==1
fixture='''#1067 after-particle movement quantity reorder。`昨日測時台に2時間行った` の write corruptionを
# meaning-preserving reorderで pre-particle canonicalへ。測時台は game1043-で確立済み fixture noun。
import copy as _copy1067
game1067_saved_index = _copy1067.deepcopy(dict(srv.experience_index))
game1067_saved_knowledge = _copy1067.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1067_write = post("昨日測時台に2時間行った")
game1067_exact = post("昨日2時間測時台に行った？")
game1067_exact_nidrop = post("昨日2時間測時台行った？")
game1067_bare_query = post("昨日測時台に行った？")
game1067_recall = post("測時台の経験は？")
game1067_state = srv.experience_index.get("測時台") == ["昨日2時間測時台に行った"] and "行き" not in srv.experience_index
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母と測時台に2時間行った")
game1067_adjunct_state = srv.experience_index.get("測時台") == ["昨日母と2時間測時台に行った"]
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日10時に測時台に2時間行った")
game1067_clock_state = srv.experience_index.get("測時台") == ["昨日10時に2時間測時台に行った"]
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日測時台に25メートル行った")
game1067_length_state = srv.experience_index.get("測時台") == ["昨日25メートル測時台に行った"]
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日測時台に2時間行かなかった")
game1067_negative_state = srv.experience_index.get("測時台") == ["昨日2時間測時台に行かなかった"]
game1067_negative_exact = post("昨日2時間測時台に行かなかった？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("明日測時台に2時間行く")
game1067_future_state = srv.experience_index.get("測時台") == ["明日2時間測時台に行く予定"]
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日測時台へ2時間行った")
game1067_he_state = srv.experience_index.get("測時台") == ["昨日2時間測時台へ行った"]
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日測時台に30分行った")
game1067_minutes_state = srv.experience_index.get("測時台") == ["昨日30分測時台に行った"]
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日測時台に２時間行った")
game1067_fullwidth_state = srv.experience_index.get("測時台") == ["昨日２時間測時台に行った"]
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日測時台に2時間行った")
game1067_corr = post("いや、3時間測時台に行った")
game1067_corr_state = srv.experience_index.get("測時台") == ["昨日3時間測時台に行った"]
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1067_saved_index)
srv.knowledge_index.update(game1067_saved_knowledge)
game1067_norm_ok = srv.reorder_after_particle_movement_quantity("測時台に2時間行った") == "2時間測時台に行った"
game1067_ok = all((
    game1067_state, game1067_adjunct_state, game1067_clock_state, game1067_length_state,
    game1067_negative_state, game1067_future_state, game1067_he_state, game1067_minutes_state,
    game1067_fullwidth_state, game1067_corr_state, game1067_norm_ok,
    game1067_exact == "昨日2時間測時台に行った。", game1067_exact_nidrop == "昨日2時間測時台に行った。",
    game1067_bare_query == "昨日2時間測時台に行った。", game1067_recall == "昨日2時間測時台に行った。",
    game1067_negative_exact == "昨日2時間測時台に行かなかった。",
    game1067_write == "はい。", game1067_corr == "はい。",
))
print("game1067_after_particle_quantity_ok:", game1067_ok)

'''
s=s.replace(marker,fixture+marker,1)
key_marker='''    "game1066_objectless_negative_inheritance_ok": game1066_ok,'''
assert s.count(key_marker)==1
s=s.replace(key_marker,'''    "game1067_after_particle_quantity_ok": game1067_ok,
'''+key_marker,1)
p.write_text(s)
print('fixture1067 inserted')
