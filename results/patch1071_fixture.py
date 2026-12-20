from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1070 count removal correction。`昨日3回走った`→`いや、走った` がtimeless junk duplicateを'''
assert s.count(marker)==1
block='''#1071 ni-drop topic-quantity fusion。`測時台2時間行った`(particle無し)が fake destination noun
# `測時台2時間` へ corruptionしていたのを、quantity hoist+particle restoreでcanonicalへ。
# greedy topicのdigit-splitting(`測時台25メートル`→`測時台2`+`5メートル`)は lookbehind guardで防止。
# 測時台は確立済みfixture noun。
import copy as _copy1071
game1071_saved_index = _copy1071.deepcopy(dict(srv.experience_index))
game1071_saved_knowledge = _copy1071.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1071_write = post("昨日測時台2時間行った")
game1071_state = srv.experience_index.get("測時台") == ["昨日2時間測時台に行った"] and "測時台2時間" not in srv.experience_index
game1071_exact = post("昨日2時間測時台に行った？")
game1071_bare = post("昨日測時台に行った？")
game1071_recall = post("測時台の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日測時台25メートル行った")
game1071_length_state = srv.experience_index.get("測時台") == ["昨日25メートル測時台に行った"] and "測時台2" not in srv.experience_index
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日測時台3回行った")
game1071_count_state = srv.experience_index.get("測時台") == ["昨日3回測時台に行った"]
game1071_count_recall = post("測時台の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日測時台20分行った")
game1071_minutes_state = srv.experience_index.get("測時台") == ["昨日20分測時台に行った"] and "測時台2" not in srv.experience_index
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母と測時台2時間行った")
game1071_adjunct_state = srv.experience_index.get("測時台") == ["昨日母と2時間測時台に行った"]
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日測時台2時間行かなかった")
game1071_negative_state = srv.experience_index.get("測時台") == ["昨日2時間測時台に行かなかった"]
game1071_negative_exact = post("昨日2時間測時台に行かなかった？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("明日測時台2時間行く")
game1071_future_state = srv.experience_index.get("測時台") == ["明日2時間測時台に行く予定"]
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日測時台２時間行った")
game1071_fullwidth_state = srv.experience_index.get("測時台") == ["昨日２時間測時台に行った"]
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1071_saved_index)
srv.knowledge_index.update(game1071_saved_knowledge)
game1071_ok = all((
    game1071_state, game1071_length_state, game1071_count_state, game1071_minutes_state,
    game1071_adjunct_state, game1071_negative_state, game1071_future_state, game1071_fullwidth_state,
    game1071_exact == "昨日2時間測時台に行った。", game1071_bare == "昨日2時間測時台に行った。",
    game1071_recall == "昨日2時間測時台に行った。", game1071_count_recall == "昨日測時台に3回行った。",
    game1071_negative_exact == "昨日2時間測時台に行かなかった。",
    game1071_write == "はい。",
))
print("game1071_nidrop_topic_quantity_fusion_ok:", game1071_ok)

'''
s=s.replace(marker,block+marker,1)
old='    "game1070_count_removal_correction_ok": game1070_ok,'
assert s.count(old)==1
s=s.replace(old,'    "game1071_nidrop_topic_quantity_fusion_ok": game1071_ok,\n'+old,1)
p.write_text(s)
print('fixture1071 inserted')
