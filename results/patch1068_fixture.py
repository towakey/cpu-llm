from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1067 after-particle movement quantity reorder。`昨日測時台に2時間行った` の write corruptionを'''
assert s.count(marker)==1
block='''#1068 duration/length unit-equivalent scope keys。`1時間`/`60分`/`1時間半`/`90分`、`1m`/`100cm`、
# `1km`/`1000m` は同じquantity claimとしてobject frame照合とnegative exact scopeで一致する。
# 非等価値(61分vs1時間)は引き続き不一致。映画/確認/泳ぎは既存fixture/lexicon noun。
import copy as _copy1068
game1068_saved_index = _copy1068.deepcopy(dict(srv.experience_index))
game1068_saved_knowledge = _copy1068.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日60分映画を見た")
game1068_obj_60_state = srv.experience_index.get("映画") == ["昨日映画を60分見た"]
game1068_obj_60_to_1h = post("昨日1時間映画を見た？")
game1068_obj_60_to_61 = post("昨日61分映画を見た？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日1時間映画を見た")
game1068_obj_1h_to_60 = post("昨日60分映画を見た？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日1時間半映画を見た")
game1068_obj_han_to_90 = post("昨日90分映画を見た？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日60分確認した")
game1068_suru_60_to_1h = post("昨日1時間確認した？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日100センチ泳いだ")
game1068_len_100_to_1m = post("昨日1メートル泳いだ？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日1000メートル泳いだ")
game1068_len_1000_to_1k = post("昨日1キロ泳いだ？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日2時間確認しなかった")
game1068_neg_120 = post("昨日120分確認しなかった？")
game1068_neg_3h = post("昨日3時間確認しなかった？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日25メートル泳がなかった")
game1068_neg_len_2500 = post("昨日2500センチ泳がなかった？")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1068_saved_index)
srv.knowledge_index.update(game1068_saved_knowledge)
game1068_key_ok = srv.quantity_notation_scope_key("1時間") == srv.quantity_notation_scope_key("60分")
game1068_key_ok = game1068_key_ok and srv.quantity_notation_scope_key("1時間半") == srv.quantity_notation_scope_key("90分")
game1068_key_ok = game1068_key_ok and srv.quantity_notation_scope_key("1時間") != srv.quantity_notation_scope_key("61分")
game1068_key_ok = game1068_key_ok and srv.quantity_notation_scope_key("100cm") == srv.quantity_notation_scope_key("1m")
game1068_key_ok = game1068_key_ok and srv.quantity_notation_scope_key("1km") == srv.quantity_notation_scope_key("1000m")
game1068_ok = all((
    game1068_obj_60_state, game1068_key_ok,
    game1068_obj_60_to_1h == "昨日映画を60分見た。",
    game1068_obj_1h_to_60 == "昨日映画を1時間見た。",
    game1068_obj_han_to_90 == "昨日映画を1時間半見た。",
    game1068_suru_60_to_1h == "昨日60分確認した。",
    game1068_len_100_to_1m == "昨日100センチ泳いだ。",
    game1068_len_1000_to_1k == "昨日1000メートル泳いだ。",
    game1068_neg_120 == "昨日2時間確認しなかった。",
    game1068_neg_len_2500 == "昨日25メートル泳がなかった。",
    game1068_obj_60_to_61.startswith("すみません"),
    game1068_neg_3h.startswith("すみません"),
))
print("game1068_unit_equivalent_quantity_scope_ok:", game1068_ok)

'''
s=s.replace(marker,block+marker,1)
old='    "game1067_after_particle_quantity_ok": game1067_ok,'
assert s.count(old)==1
s=s.replace(old,'    "game1068_unit_equivalent_quantity_scope_ok": game1068_ok,\n'+old,1)
p.write_text(s)
print('fixture1068 inserted')
