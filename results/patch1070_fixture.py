from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1069 count after-particle movement reorder。`測時台に3回行った` も `行き` stem下の corruptionへ'''
assert s.count(marker)==1
block='''#1070 count removal correction。`昨日3回走った`→`いや、走った` がtimeless junk duplicateを
# 書いていたcorruptionを、count=1 reset(bare occurrenceへのjustified broadening)へ。
# count additionは全frame既存開通を確認済み。走り/映画/計測館/確認は確立済みfixture/lexicon noun。
import copy as _copy1070
game1070_saved_index = _copy1070.deepcopy(dict(srv.experience_index))
game1070_saved_knowledge = _copy1070.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日3回走った")
game1070_intrans_ack = post("いや、走った")
game1070_intrans_state = srv.experience_index.get("走り") == ["昨日3回走った"] and srv.experience_index.get("__counts__", {}).get("昨日3回走った") == 1
game1070_intrans_recall = post("走りの経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日3回映画を見た")
game1070_object_ack = post("いや、映画を見た")
game1070_object_state = srv.experience_index.get("映画") == ["昨日映画を3回見た"] and srv.experience_index.get("__counts__", {}).get("昨日映画を3回見た") == 1
game1070_object_recall = post("映画の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日3回計測館に行った")
game1070_movement_ack = post("いや、計測館に行った")
game1070_movement_state = srv.experience_index.get("計測館") == ["昨日3回計測館に行った"] and srv.experience_index.get("__counts__", {}).get("昨日3回計測館に行った") == 1
game1070_movement_recall = post("計測館の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日3回確認した")
game1070_suru_ack = post("いや、確認した")
game1070_suru_state = srv.experience_index.get("確認") == ["昨日3回確認した"] and srv.experience_index.get("__counts__", {}).get("昨日3回確認した") == 1
game1070_suru_recall = post("確認の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日3回走った")
game1070_corr5 = post("いや、5回走った")
game1070_corr5_state = srv.experience_index.get("__counts__", {}).get("昨日3回走った") == 5
game1070_corr5_recall = post("走りの経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日走った")
game1070_addition_state = post("いや、3回走った") == "はい。" and srv.experience_index.get("__counts__", {}).get("昨日走った") == 3
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1070_saved_index)
srv.knowledge_index.update(game1070_saved_knowledge)
game1070_ok = all((
    game1070_intrans_state, game1070_object_state, game1070_movement_state, game1070_suru_state,
    game1070_corr5_state, game1070_addition_state,
    game1070_intrans_recall == "昨日走った。", game1070_object_recall == "昨日映画を見た。",
    game1070_movement_recall == "昨日計測館に行った。", game1070_suru_recall == "昨日確認した。",
    game1070_corr5_recall == "昨日5回走った。",
    game1070_intrans_ack == "はい。", game1070_object_ack == "はい。",
    game1070_movement_ack == "はい。", game1070_suru_ack == "はい。", game1070_corr5 == "はい。",
))
print("game1070_count_removal_correction_ok:", game1070_ok)

'''
s=s.replace(marker,block+marker,1)
old='    "game1069_count_after_particle_reorder_ok": game1069_ok,'
assert s.count(old)==1
s=s.replace(old,'    "game1070_count_removal_correction_ok": game1070_ok,\n'+old,1)
p.write_text(s)
print('fixture1070 inserted')
