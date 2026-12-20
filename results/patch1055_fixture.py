from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1054 object positive quantity addition/removal。objectless inputは target object topicを引き継ぎ、'''
assert s.count(marker)==1
fixture='''#1055 movement positive quantity addition/removal。explicit movement input限定で
# bare positiveへの追加と quantity positiveからの削除を target replacementへ。測光所/灯台岬は insertion 前 grep 0。
import copy as _copy1055
game1055_saved_index = _copy1055.deepcopy(dict(srv.experience_index))
game1055_saved_knowledge = _copy1055.deepcopy(dict(srv.knowledge_index))

def game1055_reset():
    srv.experience_index.clear()
    srv.knowledge_index.clear()

def game1055_correct(base, correction):
    game1055_reset()
    post(base)
    return post(correction)

game1055_reset()
post("昨日測光所に行った")
game1055_add_ack = post("いや、2時間測光所に行った")
game1055_add_bare_query = post("昨日測光所に行った？")
game1055_add_exact_query = post("昨日2時間測光所に行った？")
game1055_add_kanji_query = post("昨日二時間測光所に行った？")
game1055_add_recall = post("測光所の経験は？")
game1055_add_state = srv.experience_index.get("測光所") == ["昨日2時間測光所に行った"]
game1055_add_nidrop_ack = game1055_correct("昨日測光所に行った", "いや、2時間測光所行った")
game1055_add_nidrop_state = srv.experience_index.get("測光所") == ["昨日2時間測光所に行った"]
game1055_add_polite_ack = game1055_correct("昨日測光所に行った", "いや、2時間測光所に行きました")
game1055_add_polite_state = srv.experience_index.get("測光所") == ["昨日2時間測光所に行きました"]
game1055_add_time_ack = game1055_correct("昨日測光所に行った", "いや、昨日2時間測光所に行った")
game1055_add_time_state = srv.experience_index.get("測光所") == ["昨日2時間測光所に行った"]
game1055_add_fullwidth_ack = game1055_correct("昨日測光所に行った", "いや、２時間測光所に行った")
game1055_add_fullwidth_state = srv.experience_index.get("測光所") == ["昨日２時間測光所に行った"]
game1055_add_minutes_ack = game1055_correct("昨日測光所に行った", "いや、30分測光所に行った")
game1055_add_minutes_state = srv.experience_index.get("測光所") == ["昨日30分測光所に行った"]
game1055_reset()
post("昨日2時間測光所に行った")
game1055_remove_ack = post("いや、測光所に行った")
game1055_remove_query = post("昨日測光所に行った？")
game1055_remove_recall = post("測光所の経験は？")
game1055_remove_state = srv.experience_index.get("測光所") == ["昨日測光所に行った"]
game1055_remove_kanji_ack = game1055_correct("昨日二時間測光所に行った", "いや、測光所に行った")
game1055_remove_kanji_state = srv.experience_index.get("測光所") == ["昨日測光所に行った"]
game1055_remove_polite_ack = game1055_correct("昨日2時間測光所に行った", "いや、測光所に行きました")
game1055_remove_polite_state = srv.experience_index.get("測光所") == ["昨日測光所に行きました"]
game1055_adjunct_add_drop_ack = game1055_correct("昨日母と測光所に行った", "いや、2時間測光所に行った")
game1055_adjunct_add_drop_state = srv.experience_index.get("測光所") == ["昨日母と2時間測光所に行った"]
game1055_adjunct_add_same_ack = game1055_correct("昨日母と測光所に行った", "いや、母と2時間測光所に行った")
game1055_adjunct_add_same_state = srv.experience_index.get("測光所") == ["昨日母と2時間測光所に行った"]
game1055_adjunct_remove_drop_ack = game1055_correct("昨日母と2時間測光所に行った", "いや、測光所に行った")
game1055_adjunct_remove_drop_state = srv.experience_index.get("測光所") == ["昨日母と測光所に行った"]
game1055_adjunct_wrong_ack = game1055_correct("昨日母と測光所に行った", "いや、父と2時間測光所に行った")
game1055_adjunct_wrong_state = srv.experience_index.get("測光所") == ["昨日母と測光所に行った", "父と2時間測光所に行った"]
game1055_clock_add_ack = game1055_correct("昨日10時に測光所に行った", "いや、2時間測光所に行った")
game1055_clock_add_state = srv.experience_index.get("測光所") == ["昨日10時に2時間測光所に行った"]
game1055_clock_remove_ack = game1055_correct("昨日10時に2時間測光所に行った", "いや、測光所に行った")
game1055_clock_remove_state = srv.experience_index.get("測光所") == ["昨日10時に測光所に行った"]
game1055_wrong_time_ack = game1055_correct("昨日測光所に行った", "いや、おととい2時間測光所に行った")
game1055_wrong_time_state = srv.experience_index.get("測光所") == ["昨日測光所に行った", "2日前2時間測光所に行った"]
game1055_wrong_dest_ack = game1055_correct("昨日測光所に行った", "いや、2時間灯台岬に行った")
game1055_wrong_dest_state = srv.experience_index.get("測光所") == ["昨日測光所に行った"] and srv.experience_index.get("灯台岬") == ["2時間灯台岬に行った"]
game1055_wrong_action_ack = game1055_correct("昨日測光所に行った", "いや、2時間測光所に来た")
game1055_wrong_action_state = srv.experience_index.get("測光所") == ["昨日測光所に行った", "2時間測光所に来た"]
game1055_particle_ack = game1055_correct("昨日測光所に行った", "いや、2時間測光所へ行った")
game1055_particle_state = srv.experience_index.get("測光所") == ["昨日測光所に行った", "2時間測光所へ行った"]
game1055_future_ack = game1055_correct("明日測光所に行く予定", "いや、2時間測光所に行った")
game1055_future_state = srv.experience_index.get("測光所") == ["明日測光所に行く予定", "2時間測光所に行った"]
game1055_count_ack = game1055_correct("昨日測光所に行った", "いや、3回測光所に行った")
game1055_count_state = srv.experience_index.get("測光所") == ["昨日測光所に行った"]
game1055_count_remove_ack = game1055_correct("昨日3回測光所に行った", "いや、測光所に行った")
game1055_count_remove_state = srv.experience_index.get("測光所") == ["昨日3回測光所に行った", "測光所に行った"]
game1055_malformed_ack = game1055_correct("昨日測光所に行った", "いや、十十時間測光所に行った")
game1055_malformed_state = srv.experience_index.get("測光所") == ["昨日測光所に行った"]
game1055_length_add_ack = game1055_correct("昨日灯台岬に行った", "いや、20メートル灯台岬に行った")
game1055_length_add_state = srv.experience_index.get("灯台岬") == ["昨日20メートル灯台岬に行った"]
game1055_length_remove_ack = game1055_correct("昨日20メートル灯台岬に行った", "いや、灯台岬に行った")
game1055_length_remove_state = srv.experience_index.get("灯台岬") == ["昨日灯台岬に行った"]
game1055_length_nidrop_ack = game1055_correct("昨日灯台岬に行った", "いや、20メートル灯台岬行った")
game1055_length_nidrop_state = srv.experience_index.get("灯台岬") == ["昨日20メートル灯台岬に行った"]
game1055_objectless_add_ack = game1055_correct("昨日測光所に行った", "いや、2時間行った")
game1055_objectless_add_state = srv.experience_index.get("測光所") == ["昨日測光所に行った"] and srv.experience_index.get("行き") == ["2時間行った"]
game1055_objectless_remove_ack = game1055_correct("昨日2時間測光所に行った", "いや、行った")
game1055_objectless_remove_state = srv.experience_index.get("測光所") == ["昨日2時間測光所に行った"] and srv.experience_index.get("行き") == ["行った"]
game1055_reset()
srv.experience_index.update(game1055_saved_index)
srv.knowledge_index.update(game1055_saved_knowledge)
game1055_parse_ok = all((
    srv.quantity_corrected_movement_event("昨日測光所に行った", "", "2時間", "測光所", "に行った") == "昨日2時間測光所に行った",
    srv.quantity_corrected_movement_event("昨日2時間測光所に行った", "", "", "測光所", "に行った") == "昨日測光所に行った",
))
game1055_ok = (
    game1055_add_state and game1055_add_nidrop_state and game1055_add_polite_state and game1055_add_time_state and game1055_add_fullwidth_state and game1055_add_minutes_state and game1055_remove_state and game1055_remove_kanji_state and game1055_remove_polite_state and game1055_adjunct_add_drop_state and game1055_adjunct_add_same_state and game1055_adjunct_remove_drop_state and game1055_adjunct_wrong_state and game1055_clock_add_state and game1055_clock_remove_state and game1055_wrong_time_state and game1055_wrong_dest_state and game1055_wrong_action_state and game1055_particle_state and game1055_future_state and game1055_count_state and game1055_count_remove_state and game1055_malformed_state and game1055_length_add_state and game1055_length_remove_state and game1055_length_nidrop_state and game1055_objectless_add_state and game1055_objectless_remove_state and game1055_parse_ok
    and game1055_add_bare_query == "昨日2時間測光所に行った。" and game1055_add_exact_query == "昨日2時間測光所に行った。" and game1055_add_kanji_query == "昨日2時間測光所に行った。" and game1055_add_recall == "昨日2時間測光所に行った。" and game1055_remove_query == "昨日測光所に行った。" and game1055_remove_recall == "昨日測光所に行った。"
    and game1055_add_ack == "はい。" and game1055_add_nidrop_ack == "はい。" and game1055_add_polite_ack == "はい。" and game1055_add_time_ack == "はい。" and game1055_add_fullwidth_ack == "はい。" and game1055_add_minutes_ack == "はい。" and game1055_remove_ack == "はい。" and game1055_remove_kanji_ack == "はい。" and game1055_remove_polite_ack == "はい。" and game1055_adjunct_add_drop_ack == "はい。" and game1055_adjunct_add_same_ack == "はい。" and game1055_adjunct_remove_drop_ack == "はい。" and game1055_adjunct_wrong_ack == "はい。" and game1055_clock_add_ack == "はい。" and game1055_clock_remove_ack == "はい。" and game1055_wrong_time_ack == "はい。" and game1055_wrong_dest_ack == "はい。" and game1055_wrong_action_ack == "はい。" and game1055_particle_ack == "はい。" and game1055_future_ack == "はい。" and game1055_length_add_ack == "はい。" and game1055_length_remove_ack == "はい。" and game1055_length_nidrop_ack == "はい。" and game1055_objectless_add_ack == "はい。" and game1055_objectless_remove_ack == "はい。"
    and game1055_malformed_ack.startswith("すみません")
)
print("game1055_movement_quantity_addrem_ok:", game1055_ok)

'''
s=s.replace(marker,fixture+marker,1)
key_marker='''    "game1054_object_quantity_addrem_ok": game1054_ok,'''
assert s.count(key_marker)==1
s=s.replace(key_marker,'''    "game1055_movement_quantity_addrem_ok": game1055_ok,
'''+key_marker,1)
p.write_text(s)
print('fixture1055 inserted')
