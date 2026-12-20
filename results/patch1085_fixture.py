from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1084 adjunct付きたり write。'''
new='''#1085 scan第4ラウンドのwrite-ack lying 2件修正。(1)nagara/zuni chain surfaceのplace adjunct——
# chain-skip regexが`で+stem+ながら+object+を`をlooseに誤matchしloc抽出がskipされていた。
# nagara/zuniはsingle-occurrence+one adjunct zoneなのでchain-skipをexempt。(2)chained transfer
# surface `手紙を母に送って映画を見た`——recipient抽出がchain-skip後段にあったため発火しなかった。
# recipient抽出はverb-anchored preciseなのでchain-skip前へ移動(te/de fragment reject付き)。
# 音楽/映画/手紙/母/計測館/寝は確立済み。
import copy as _copy1085
game1085_saved_index = _copy1085.deepcopy(dict(srv.experience_index))
game1085_saved_knowledge = _copy1085.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日計測館で走りながら音楽を聞いた")
game1085_nagara_place = srv.experience_index.get("計測館") == ["昨日計測館で走りながら音楽を聞いた"]
game1085_nagara_place_recall = post("計測館の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母に手紙を送って映画を見た")
game1085_chain_recipient = srv.experience_index.get("母") == ["昨日手紙を母に送って映画を見た"]
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て母に手紙を送った")
game1085_te_fragment_nofalse = "見て母" not in srv.experience_index
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見てから家で本を読んだ")
game1085_real_chain_skip_kept = "家" not in srv.experience_index
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1085_saved_index)
srv.knowledge_index.update(game1085_saved_knowledge)
game1085_ok = all((
    game1085_nagara_place, game1085_chain_recipient, game1085_te_fragment_nofalse, game1085_real_chain_skip_kept,
    game1085_nagara_place_recall == "昨日計測館で走りながら音楽を聞いた。",
))
print("game1085_chain_compound_extraction_ok:", game1085_ok)

#1084 adjunct付きたり write。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1084_adjunct_tari_write_ok": game1084_ok,'''
new3='''    "game1085_chain_compound_extraction_ok": game1085_ok,
    "game1084_adjunct_tari_write_ok": game1084_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1085 inserted')
