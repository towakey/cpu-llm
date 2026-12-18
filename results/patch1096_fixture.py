from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1095 exact restatement correction noop。'''
new='''#1096 quantity+adjunct simultaneous correction。`昨日2時間計測館で映画を見た`後の`いや、3時間家で映画を見た`は
# canonical surfaceがquantityをaction segment内に持つためaction比較が不一致でskipされindependent write化
# していた(scan 10、lying-adjacent)。base actionをleading duration/length quantity moduloで比較し、
# adjunct+quantity+baseを一体rewrite。count(回)はEVENT_COUNT_KEY metadataがstale化するため対象外。
# application armはnew_adjunctがquantity終端のときold quantityをstrip必須(初版は`3時間2時間見た`重複)。
# quantity非言及のpure adjunct訂正はold quantityをkeep(訂正はplaceのみでduration非撤回)。
# 計測館/家/映画は確立済み。
import copy as _copy1096
game1096_saved_index = _copy1096.deepcopy(dict(srv.experience_index))
game1096_saved_knowledge = _copy1096.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日2時間計測館で映画を見た")
game1096_corr = post("いや、3時間家で映画を見た")
game1096_keys = srv.experience_index.get("映画") == ["昨日映画を家で3時間見た"] and srv.experience_index.get("家") == ["昨日映画を家で3時間見た"] and "計測館" not in srv.experience_index
game1096_exact = post("昨日3時間家で映画を見た？")
game1096_oldgone = post("昨日2時間計測館で映画を見た？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日2時間計測館で映画を見た")
post("いや、家で映画を見た")
game1096_qtykeep = srv.experience_index.get("映画") == ["昨日映画を家で2時間見た"]
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日2回計測館で映画を見た")
post("いや、3回家で映画を見た")
game1096_countguard = srv.experience_index.get("映画") == ["昨日映画を計測館で2回見た", "映画を家で3回見た"]
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1096_saved_index)
srv.knowledge_index.update(game1096_saved_knowledge)
game1096_ok = all((
    game1096_keys, game1096_qtykeep, game1096_countguard,
    game1096_exact == "昨日映画を家で3時間見た。",
    game1096_oldgone == "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。",
    game1096_corr == "はい。",
))
print("game1096_qty_adjunct_correction_ok:", game1096_ok)

#1095 exact restatement correction noop。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1095_restatement_correction_noop_ok": game1095_ok,'''
new3='''    "game1096_qty_adjunct_correction_ok": game1096_ok,
    "game1095_restatement_correction_noop_ok": game1095_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1096 inserted')
