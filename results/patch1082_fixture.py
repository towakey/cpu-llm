from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1081 transfer recipient compound-index。'''
new='''#1082 ながら simultaneous-activity chain write。`昨日走りながら音楽を聞いた` はsubordinate-clause
# guardでhonest-None rejectだった。coverage側のwrite-ack lying——真値surfaceがack無しに落ちる。
# primary=main-clause object(音楽)、background stem(走り)はcore compound key(multi-event semanticsで
# correction guardも保護)。quantity-led stem/objectはchain parse reject+early returnでgeneral frameへの
# leakage(meaning-changing reorder/fake topic)を防止。plain query照合はte-chainと同じgapで残件。
# 音楽は新規fixture noun(grep count 0確認済み)、走り/泳ぎ/母は確立済み。
import copy as _copy1082
game1082_saved_index = _copy1082.deepcopy(dict(srv.experience_index))
game1082_saved_knowledge = _copy1082.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1082_write = post("昨日走りながら音楽を聞いた")
game1082_keys = srv.experience_index.get("音楽") == ["昨日走りながら音楽を聞いた"] and srv.experience_index.get("走り") == ["昨日走りながら音楽を聞いた"]
game1082_recall_obj = post("音楽の経験は？")
game1082_recall_stem = post("走りの経験は？")
game1082_exact = post("昨日走りながら音楽を聞いた？")
srv.experience_index.clear()
srv.knowledge_index.clear()
game1082_quantity_bg_rejected = post("昨日3回走りながら音楽を聞いた") != "はい。"
game1082_quantity_obj_rejected = post("昨日走りながら3回音楽を聞いた") != "はい。"
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1082_saved_index)
srv.knowledge_index.update(game1082_saved_knowledge)
game1082_ok = all((
    game1082_keys, game1082_quantity_bg_rejected, game1082_quantity_obj_rejected,
    game1082_recall_obj == "昨日走りながら音楽を聞いた。",
    game1082_recall_stem == "昨日走りながら音楽を聞いた。",
    game1082_exact == "昨日走りながら音楽を聞いた。",
    game1082_write == "はい。",
))
print("game1082_nagara_chain_write_ok:", game1082_ok)

#1081 transfer recipient compound-index。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1081_transfer_recipient_compound_index_ok": game1081_ok,'''
new3='''    "game1082_nagara_chain_write_ok": game1082_ok,
    "game1081_transfer_recipient_compound_index_ok": game1081_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1082 inserted')
