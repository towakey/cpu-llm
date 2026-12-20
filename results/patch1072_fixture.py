from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1071 ni-drop topic-quantity fusion。`測時台2時間行った`(particle無し)が fake destination noun'''
assert s.count(marker)==1
block='''#1072 count query metadata truth照合。count correctionはmetadata countをretuneするがsurfaceの
# infix化石countは残るため、訂正後に真のcountを名指しするexact queryがstrict rejectされ
# 化石count queryがechoする inverted truthfulnessだった。metadata count一致でもpassする。
# 映画は確立済みlexicon noun。
import copy as _copy1072
game1072_saved_index = _copy1072.deepcopy(dict(srv.experience_index))
game1072_saved_knowledge = _copy1072.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日3回映画を見た")
game1072_pre_wrong = post("昨日5回映画を見た？")
game1072_pre_exact = post("昨日3回映画を見た？")
game1072_corr = post("いや、5回映画を見た")
game1072_post_true = post("昨日5回映画を見た？")
game1072_post_infix_true = post("昨日映画を5回見た？")
game1072_post_fossil = post("昨日3回映画を見た？")
game1072_post_bare = post("昨日映画を見た？")
game1072_post_wrong = post("昨日2回映画を見た？")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1072_saved_index)
srv.knowledge_index.update(game1072_saved_knowledge)
game1072_ok = all((
    game1072_pre_wrong.startswith("すみません"), game1072_pre_exact == "昨日映画を3回見た。",
    game1072_post_true == "昨日映画を5回見た。", game1072_post_infix_true == "昨日映画を5回見た。",
    game1072_post_fossil == "昨日映画を5回見た。", game1072_post_bare == "昨日映画を5回見た。",
    game1072_post_wrong.startswith("すみません"),
    game1072_corr == "はい。",
))
print("game1072_count_query_metadata_truth_ok:", game1072_ok)

'''
s=s.replace(marker,block+marker,1)
old='    "game1071_nidrop_topic_quantity_fusion_ok": game1071_ok,'
assert s.count(old)==1
s=s.replace(old,'    "game1072_count_query_metadata_truth_ok": game1072_ok,\n'+old,1)
p.write_text(s)
print('fixture1072 inserted')
