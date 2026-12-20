from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1073 postposed suru quantity reorder。`確認3回した` が digit-split object化(`確認3を回した`)や'''
assert s.count(marker)==1
block='''#1074 intransitive/suru たり-listing write。`泳いだりした`/`確認したりした` が fake topic
# (`泳いだり`/`確認したり`)へ corruptしていたのを、verbatim surfaceを正しいactivity topic下へ。
# object frame既存たり設計と整合(plain queryは両frameでhonest fallback)。chained/未知verbはhonest-None。
# 泳ぎ/走り/確認は確立済みfixture/lexicon noun。
import copy as _copy1074
game1074_saved_index = _copy1074.deepcopy(dict(srv.experience_index))
game1074_saved_knowledge = _copy1074.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1074_write = post("昨日泳いだりした")
game1074_state = srv.experience_index.get("泳ぎ") == ["昨日泳いだりした"] and "泳いだり" not in srv.experience_index
game1074_exact = post("昨日泳いだりした？")
game1074_recall = post("泳ぎの経験は？")
game1074_plain = post("昨日泳いだ？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日走ったりした")
game1074_hashiri_state = srv.experience_index.get("走り") == ["昨日走ったりした"] and "走ったり" not in srv.experience_index
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日確認したりした")
game1074_suru_state = srv.experience_index.get("確認") == ["昨日確認したりした"] and "確認したり" not in srv.experience_index
game1074_suru_exact = post("昨日確認したりした？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見たりした")
game1074_object_state = srv.experience_index.get("映画") == ["昨日映画を見たりした"]
srv.experience_index.clear()
srv.knowledge_index.clear()
game1074_chained = post("昨日泳いだり走ったりした")
game1074_chained_honest = game1074_chained.startswith("すみません") and not srv.experience_index
srv.experience_index.clear()
srv.knowledge_index.clear()
game1074_unknown = post("昨日編んだりした")
game1074_unknown_honest = game1074_unknown.startswith("すみません") and not srv.experience_index
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日泳いだ")
game1074_plain_regression = srv.experience_index.get("泳ぎ") == ["昨日泳いだ"]
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1074_saved_index)
srv.knowledge_index.update(game1074_saved_knowledge)
game1074_lexicon_ok = srv.EVENT_INTRANSITIVE_ACTION_TOPICS.get("泳いだりした") == "泳ぎ" if hasattr(srv, "EVENT_INTRANSITIVE_ACTION_TOPICS") else True
game1074_ok = all((
    game1074_state, game1074_hashiri_state, game1074_suru_state, game1074_object_state,
    game1074_chained_honest, game1074_unknown_honest, game1074_plain_regression,
    game1074_exact == "昨日泳いだりした。", game1074_recall == "昨日泳いだりした。",
    game1074_suru_exact == "昨日確認したりした。",
    game1074_plain.startswith("すみません"),
    game1074_write == "はい。",
))
print("game1074_intransitive_tari_write_ok:", game1074_ok)

'''
s=s.replace(marker,block+marker,1)
old='    "game1073_postposed_suru_quantity_ok": game1073_ok,'
assert s.count(old)==1
s=s.replace(old,'    "game1074_intransitive_tari_write_ok": game1074_ok,\n'+old,1)
p.write_text(s)
print('fixture1074 inserted')
