from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1078 companion compound-index+single-と list split。`母と映画を見た`/`母と計測館に行った` は'''
assert s.count(marker)==1
block='''#1079 goal/source movement compound-index+まで fusion corruption修正。`計測館まで歩いた` は
# loc抽出が`まで`を`で`と誤認し`計測館ま`のfake keyを生成するcorruptionだった(ま-ending rejectで
# 修正、埼玉型の稀なplace nounはdocumented casualty)。`まで`goalと`から`sourceはsurfaceが場所との
# 関与をassertするためtruthful key。計測館/映画は確立済み、歩きはlexicon noun。
import copy as _copy1079
game1079_saved_index = _copy1079.deepcopy(dict(srv.experience_index))
game1079_saved_knowledge = _copy1079.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1079_write = post("昨日計測館まで歩いた")
game1079_made = srv.experience_index.get("計測館") == ["昨日計測館まで歩いた"] and "計測館ま" not in srv.experience_index
game1079_made_recall = post("計測館の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日計測館から歩いた")
game1079_kara = srv.experience_index.get("計測館") == ["昨日計測館から歩いた"]
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日計測館で泳いだ")
game1079_loc_regression = "計測館" in srv.experience_index
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日10時から映画を見た")
game1079_clock_nofalse = srv.experience_index.get("10時") is None and srv.experience_index.get("映画") is not None
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見てから本を読んだ")
game1079_tekara_nofalse = "見" not in srv.experience_index and "見て" not in srv.experience_index
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1079_saved_index)
srv.knowledge_index.update(game1079_saved_knowledge)
game1079_ok = all((
    game1079_made, game1079_kara, game1079_loc_regression, game1079_clock_nofalse, game1079_tekara_nofalse,
    game1079_made_recall == "昨日計測館まで歩いた。",
    game1079_write == "はい。",
))
print("game1079_goal_source_compound_index_ok:", game1079_ok)

'''
s=s.replace(marker,block+marker,1)
old='    "game1078_companion_compound_index_ok": game1078_ok,'
assert s.count(old)==1
s=s.replace(old,'    "game1079_goal_source_compound_index_ok": game1079_ok,\n'+old,1)
p.write_text(s)
print('fixture1079 inserted')
