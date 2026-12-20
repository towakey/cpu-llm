from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1072 count query metadata truth照合。count correctionはmetadata countをretuneするがsurfaceの'''
assert s.count(marker)==1
block='''#1073 postposed suru quantity reorder。`確認3回した` が digit-split object化(`確認3を回した`)や
# fake topic fusion(`確認2時間`)へ corruptしていたのを、quantity hoistでcanonical `3回確認した`へ。
# 確認/予約は確立済みfixture/lexicon noun。
import copy as _copy1073
game1073_saved_index = _copy1073.deepcopy(dict(srv.experience_index))
game1073_saved_knowledge = _copy1073.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1073_write = post("昨日確認3回した")
game1073_count_state = srv.experience_index.get("確認") == ["昨日3回確認した"] and "確認3" not in srv.experience_index
game1073_count_recall = post("確認の経験は？")
game1073_count_exact = post("昨日3回確認した？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日確認2時間した")
game1073_duration_state = srv.experience_index.get("確認") == ["昨日2時間確認した"] and "確認2時間" not in srv.experience_index
game1073_duration_recall = post("確認の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日予約3回した")
game1073_yoyaku_state = srv.experience_index.get("予約") == ["昨日3回予約した"]
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日確認25メートルした")
game1073_length_state = srv.experience_index.get("確認") == ["昨日25メートル確認した"] and "確認25メートル" not in srv.experience_index
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母と確認3回した")
game1073_adjunct_state = srv.experience_index.get("確認") == ["昨日母と3回確認した"]
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日確認した")
game1073_plain_state = srv.experience_index.get("確認") == ["昨日確認した"]
srv.experience_index.clear()
srv.knowledge_index.clear()
game1073_neg_ack = post("昨日確認3回しなかった")
game1073_neg_honest = game1073_neg_ack.startswith("すみません") and not srv.experience_index.get("確認") and "確認3" not in srv.experience_index
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1073_saved_index)
srv.knowledge_index.update(game1073_saved_knowledge)
game1073_norm_ok = srv.reorder_postposed_suru_quantity("確認3回した") == "3回確認した"
game1073_ok = all((
    game1073_count_state, game1073_duration_state, game1073_yoyaku_state, game1073_length_state,
    game1073_adjunct_state, game1073_plain_state, game1073_neg_honest, game1073_norm_ok,
    game1073_count_recall == "昨日3回確認した。", game1073_count_exact == "昨日3回確認した。",
    game1073_duration_recall == "昨日2時間確認した。",
    game1073_write == "はい。",
))
print("game1073_postposed_suru_quantity_ok:", game1073_ok)

'''
s=s.replace(marker,block+marker,1)
old='    "game1072_count_query_metadata_truth_ok": game1072_ok,'
assert s.count(old)==1
s=s.replace(old,'    "game1073_postposed_suru_quantity_ok": game1073_ok,\n'+old,1)
p.write_text(s)
print('fixture1073 inserted')
