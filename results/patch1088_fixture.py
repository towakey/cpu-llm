from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1087 bare delete-shape routing修正。'''
new='''#1088 chain plain query entailment。`映画を見て本を読んだ`等のchain memoryにplain query
# `映画を見た？`/`本を読んだ？`が届かないchain-wide write-ack lying gapを解消。stored surfaceが
# queried object+stem clauseをverbatim含有すればecho——chainはstandalone writeと同じ強さで
# object actionをassertする。compound claim guard: stem後続がに/る/よう/te-ki roundtrip auxiliaryの
# 場合はreject——`見に行った`(purpose #1007)と`買ってこなかった`(exact compound #1019)はassertion
# ではない。映画/本/音楽/計測館/藍染反物/保存瓶は確立済み。
import copy as _copy1088
game1088_saved_index = _copy1088.deepcopy(dict(srv.experience_index))
game1088_saved_knowledge = _copy1088.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て本を読んだ")
game1088_te_first = post("昨日映画を見た？")
game1088_te_second = post("昨日本を読んだ？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日走りながら音楽を聞いた")
game1088_nagara = post("昨日音楽を聞いた？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日計測館に行って映画を見た")
game1088_movement_chain = post("昨日映画を見た？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日藍染反物見に行った")
game1088_purpose_guard = post("昨日藍染反物を見た？") != "昨日藍染反物を見に行った。"
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日保存瓶買ってきませんでした")
game1088_teki_guard = post("昨日保存瓶買った？") != "昨日保存瓶を買ってこなかった。"
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1088_saved_index)
srv.knowledge_index.update(game1088_saved_knowledge)
game1088_ok = all((
    game1088_te_first == "昨日映画を見て本を読んだ。",
    game1088_te_second == "昨日映画を見て本を読んだ。",
    game1088_nagara == "昨日走りながら音楽を聞いた。",
    game1088_movement_chain == "昨日計測館に行って映画を見た。",
    game1088_purpose_guard, game1088_teki_guard,
))
print("game1088_chain_plain_query_entailment_ok:", game1088_ok)

#1087 bare delete-shape routing修正。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1087_bare_delete_shape_routing_ok": game1087_ok,'''
new3='''    "game1088_chain_plain_query_entailment_ok": game1088_ok,
    "game1087_bare_delete_shape_routing_ok": game1087_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1088 inserted')
