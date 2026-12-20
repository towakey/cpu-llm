from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1059 negative suru quantity correction。negative targetへの full-action/bare correctionを'''
assert s.count(marker)==1
fixture='''#1060 negative suru positive inverse。quantity付き negative suru targetへの positive correctionを
# retraction+writeへ。確認/練習は fixed stem lexicon nounで static grep 0にできない既存例外。
import copy as _copy1060
game1060_saved_index = _copy1060.deepcopy(dict(srv.experience_index))
game1060_saved_knowledge = _copy1060.deepcopy(dict(srv.knowledge_index))

def game1060_reset():
    srv.experience_index.clear()
    srv.knowledge_index.clear()

def game1060_correct(base, correction):
    game1060_reset()
    post(base)
    return post(correction)

game1060_reset()
post("昨日2時間確認しなかった")
game1060_full_ack = post("いや、3時間確認した")
game1060_positive_query = post("昨日3時間確認した？")
game1060_negative_query = post("昨日3時間確認しなかった？")
game1060_old_query = post("昨日2時間確認しなかった？")
game1060_recall = post("確認の経験は？")
game1060_full_state = srv.experience_index.get("確認") == ["昨日3時間確認した"]
game1060_bare_ack = game1060_correct("昨日2時間確認しなかった", "いや、確認した")
game1060_bare_state = srv.experience_index.get("確認") == ["昨日確認した"]
game1060_polite_ack = game1060_correct("昨日2時間確認しなかった", "いや、3時間確認しました")
game1060_polite_state = srv.experience_index.get("確認") == ["昨日3時間確認しました"]
game1060_time_ack = game1060_correct("昨日2時間確認しなかった", "いや、昨日3時間確認した")
game1060_time_state = srv.experience_index.get("確認") == ["昨日3時間確認した"]
game1060_adjunct_drop_ack = game1060_correct("昨日母と2時間確認しなかった", "いや、3時間確認した")
game1060_adjunct_drop_state = srv.experience_index.get("確認") == ["昨日3時間確認した"]
game1060_adjunct_same_ack = game1060_correct("昨日母と2時間確認しなかった", "いや、母と3時間確認した")
game1060_adjunct_same_state = srv.experience_index.get("確認") == ["昨日母と3時間確認した"]
game1060_adjunct_wrong_ack = game1060_correct("昨日母と2時間確認しなかった", "いや、父と3時間確認した")
game1060_adjunct_wrong_state = srv.experience_index.get("確認") == ["昨日母と2時間確認しなかった", "父と3時間確認した"]
game1060_clock_ack = game1060_correct("昨日10時に2時間確認しなかった", "いや、3時間確認した")
game1060_clock_state = srv.experience_index.get("確認") == ["昨日3時間確認した"]
game1060_wrong_time_ack = game1060_correct("昨日2時間確認しなかった", "いや、おととい3時間確認した")
game1060_wrong_time_state = srv.experience_index.get("確認") == ["昨日2時間確認しなかった", "2日前3時間確認した"]
game1060_wrong_action_ack = game1060_correct("昨日2時間確認しなかった", "いや、3時間練習した")
game1060_wrong_action_state = srv.experience_index.get("確認") == ["昨日2時間確認しなかった"] and srv.experience_index.get("練習") == ["3時間練習した"]
game1060_count_ack = game1060_correct("昨日2時間確認しなかった", "いや、3回確認した")
game1060_count_state = srv.experience_index.get("確認") == ["昨日2時間確認しなかった", "3回確認した"]
game1060_length_ack = game1060_correct("昨日2時間確認しなかった", "いや、20メートル確認した")
game1060_length_state = srv.experience_index.get("確認") == ["昨日2時間確認しなかった", "20メートル確認した"]
game1060_renshu_ack = game1060_correct("昨日2時間練習しなかった", "いや、3時間練習した")
game1060_renshu_state = srv.experience_index.get("練習") == ["昨日3時間練習した"]
game1060_bare_target_ack = game1060_correct("昨日確認しなかった", "いや、3時間確認した")
game1060_bare_target_state = srv.experience_index.get("確認") == ["昨日3時間確認した"]
game1060_reset()
srv.experience_index.update(game1060_saved_index)
srv.knowledge_index.update(game1060_saved_knowledge)
game1060_ok = (
    game1060_full_state and game1060_bare_state and game1060_polite_state and game1060_time_state and game1060_adjunct_drop_state and game1060_adjunct_same_state and game1060_adjunct_wrong_state and game1060_clock_state and game1060_wrong_time_state and game1060_wrong_action_state and game1060_count_state and game1060_length_state and game1060_renshu_state and game1060_bare_target_state
    and game1060_positive_query == "昨日3時間確認した。" and game1060_negative_query == "昨日3時間確認した。" and game1060_recall == "昨日3時間確認した。"
    and game1060_old_query.startswith("すみません")
    and game1060_full_ack == "はい。" and game1060_bare_ack == "はい。" and game1060_polite_ack == "はい。" and game1060_time_ack == "はい。" and game1060_adjunct_drop_ack == "はい。" and game1060_adjunct_same_ack == "はい。" and game1060_clock_ack == "はい。" and game1060_renshu_ack == "はい。" and game1060_bare_target_ack == "はい。"
    and game1060_adjunct_wrong_ack == "はい。" and game1060_wrong_time_ack == "はい。" and game1060_wrong_action_ack == "はい。" and game1060_count_ack == "はい。" and game1060_length_ack == "はい。"
)
print("game1060_negative_suru_inverse_ok:", game1060_ok)

'''
s=s.replace(marker,fixture+marker,1)
key_marker='''    "game1059_negative_suru_correction_ok": game1059_ok,'''
assert s.count(key_marker)==1
s=s.replace(key_marker,'''    "game1060_negative_suru_inverse_ok": game1060_ok,
'''+key_marker,1)
p.write_text(s)
print('fixture1060 inserted')
