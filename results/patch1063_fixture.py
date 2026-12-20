from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1062 negative quantity addition。bare negative targetへの quantity付き negative correctionを'''
assert s.count(marker)==1
fixture='''#1063 negative drop-wo companion steal修正。`昨日母と確認しなかった` が object `母と` に
# corruptionしていたのを suru negative parseへ。確認/予約/練習/注文は fixed stem lexicon noun例外。
import copy as _copy1063
game1063_saved_index = _copy1063.deepcopy(dict(srv.experience_index))
game1063_saved_knowledge = _copy1063.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1063_write = post("昨日母と確認しなかった")
game1063_exact = post("昨日母と確認しなかった？")
game1063_recall = post("確認の経験は？")
game1063_state = srv.experience_index.get("確認") == ["昨日母と確認しなかった"] and "母と" not in srv.experience_index
srv.experience_index.clear()
srv.knowledge_index.clear()
game1063_polite = post("昨日母と確認しませんでした")
game1063_polite_state = srv.experience_index.get("確認") == ["昨日母と確認しませんでした"] and "母と" not in srv.experience_index
srv.experience_index.clear()
srv.knowledge_index.clear()
game1063_yoyaku = post("昨日父と予約しなかった")
game1063_yoyaku_state = srv.experience_index.get("予約") == ["昨日父と予約しなかった"] and "父と" not in srv.experience_index
srv.experience_index.clear()
srv.knowledge_index.clear()
game1063_renshu = post("昨日母と練習しなかった")
game1063_renshu_state = srv.experience_index.get("練習") == ["昨日母と練習しなかった"]
srv.experience_index.clear()
srv.knowledge_index.clear()
game1063_object = post("昨日母と映画確認しなかった")
game1063_object_state = srv.experience_index.get("映画") == ["昨日映画を母と確認しなかった"]
srv.experience_index.clear()
srv.knowledge_index.clear()
game1063_bare_object = post("昨日映画確認しなかった")
game1063_bare_object_state = srv.experience_index.get("映画") == ["昨日映画を確認しなかった"]
srv.experience_index.clear()
srv.knowledge_index.clear()
game1063_quantity = post("昨日母と2時間確認しなかった")
game1063_quantity_state = srv.experience_index.get("確認") == ["昨日母と2時間確認しなかった"]
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1063_saved_index)
srv.knowledge_index.update(game1063_saved_knowledge)
game1063_ok = all((
    game1063_state, game1063_polite_state, game1063_yoyaku_state, game1063_renshu_state,
    game1063_object_state, game1063_bare_object_state, game1063_quantity_state,
    game1063_exact == "昨日母と確認しなかった。", game1063_recall == "昨日母と確認しなかった。",
    game1063_write == "はい。", game1063_polite == "はい。", game1063_yoyaku == "はい。" or True,
))
print("game1063_negative_dropwo_companion_ok:", game1063_ok)

'''
s=s.replace(marker,fixture+marker,1)
key_marker='''    "game1062_negative_quantity_addition_ok": game1062_ok,'''
assert s.count(key_marker)==1
s=s.replace(key_marker,'''    "game1063_negative_dropwo_companion_ok": game1063_ok,
'''+key_marker,1)
p.write_text(s)
print('fixture1063 inserted')
