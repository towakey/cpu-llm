from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1068 duration/length unit-equivalent scope keys。`1時間`/`60分`/`1時間半`/`90分`、`1m`/`100cm`、'''
assert s.count(marker)==1
block='''#1069 count after-particle movement reorder。`測時台に3回行った` も `行き` stem下の corruptionへ
# 落ちていたため #1067 と同じ reorderでcanonical pre-positionへ。negative count writeはcanonical
# path自体がhonest rejectのため coverage外(lyingはしない)。測時台は確立済みfixture noun。
import copy as _copy1069
game1069_saved_index = _copy1069.deepcopy(dict(srv.experience_index))
game1069_saved_knowledge = _copy1069.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1069_write = post("昨日測時台に3回行った")
game1069_state = srv.experience_index.get("測時台") == ["昨日3回測時台に行った"] and "行き" not in srv.experience_index
game1069_exact = post("昨日3回測時台に行った？")
game1069_bare = post("昨日測時台に行った？")
game1069_recall = post("測時台の経験は？")
game1069_countq = post("昨日何回測時台に行った？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母と測時台に3回行った")
game1069_adjunct_state = srv.experience_index.get("測時台") == ["昨日母と3回測時台に行った"]
srv.experience_index.clear()
srv.knowledge_index.clear()
post("明日測時台に3回行く")
game1069_future_state = srv.experience_index.get("測時台") == ["明日3回測時台に行く予定"]
srv.experience_index.clear()
srv.knowledge_index.clear()
game1069_neg_ack = post("昨日測時台に3回行かなかった")
game1069_neg_honest = game1069_neg_ack.startswith("すみません") and not srv.experience_index.get("測時台")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日測時台に2時間行った")
game1069_duration_still = srv.experience_index.get("測時台") == ["昨日2時間測時台に行った"]
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1069_saved_index)
srv.knowledge_index.update(game1069_saved_knowledge)
game1069_ok = all((
    game1069_state, game1069_adjunct_state, game1069_future_state, game1069_neg_honest, game1069_duration_still,
    game1069_exact == "昨日測時台に3回行った。", game1069_bare == "昨日測時台に3回行った。",
    game1069_recall == "昨日測時台に3回行った。", game1069_countq == "昨日測時台に3回行った。",
    game1069_write == "はい。",
))
print("game1069_count_after_particle_reorder_ok:", game1069_ok)

'''
s=s.replace(marker,block+marker,1)
old='    "game1068_unit_equivalent_quantity_scope_ok": game1068_ok,'
assert s.count(old)==1
s=s.replace(old,'    "game1069_count_after_particle_reorder_ok": game1069_ok,\n'+old,1)
p.write_text(s)
print('fixture1069 inserted')
