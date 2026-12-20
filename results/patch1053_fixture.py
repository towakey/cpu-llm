from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1051 positive object polarity+quantity simultaneous correction。positive object duration
'''
assert s.count(marker)==1
fixture='''#1053 intransitive positive quantity addition/removal。correction contextでは
# bare positiveへのduration/length追加と quantity positiveからのquantity削除を target replacementへ。
# 笑いは insertion 前 grep 0。泳ぎは length-natural な既存 fixed-stem exception。
import copy as _copy1053
game1053_saved_index = _copy1053.deepcopy(dict(srv.experience_index))
game1053_saved_knowledge = _copy1053.deepcopy(dict(srv.knowledge_index))

def game1053_reset():
    srv.experience_index.clear()
    srv.knowledge_index.clear()

def game1053_correct(base, correction):
    game1053_reset()
    post(base)
    return post(correction)

game1053_reset()
post("昨日笑った")
game1053_add_ack = post("いや、2時間笑った")
game1053_add_bare_query = post("昨日笑った？")
game1053_add_exact_query = post("昨日2時間笑った？")
game1053_add_kanji_query = post("昨日二時間笑った？")
game1053_add_fullwidth_query = post("昨日２時間笑った？")
game1053_add_recall = post("笑いの経験は？")
game1053_add_state = srv.experience_index.get("笑い") == ["昨日2時間笑った"]
game1053_remove_ack = game1053_correct("昨日2時間笑った", "いや、笑った")
game1053_remove_query = post("昨日笑った？")
game1053_remove_recall = post("笑いの経験は？")
game1053_remove_state = srv.experience_index.get("笑い") == ["昨日笑った"]
game1053_add_polite_ack = game1053_correct("昨日笑った", "いや、2時間笑いました")
game1053_add_polite_state = srv.experience_index.get("笑い") == ["昨日2時間笑いました"]
game1053_remove_polite_ack = game1053_correct("昨日2時間笑った", "いや、笑いました")
game1053_remove_polite_state = srv.experience_index.get("笑い") == ["昨日笑いました"]
game1053_add_time_ack = game1053_correct("昨日笑った", "いや、昨日2時間笑った")
game1053_add_time_state = srv.experience_index.get("笑い") == ["昨日2時間笑った"]
game1053_add_fullwidth_ack = game1053_correct("昨日笑った", "いや、２時間笑った")
game1053_add_fullwidth_state = srv.experience_index.get("笑い") == ["昨日２時間笑った"]
game1053_add_minutes_ack = game1053_correct("昨日笑った", "いや、30分笑った")
game1053_add_minutes_state = srv.experience_index.get("笑い") == ["昨日30分笑った"]
game1053_remove_kanji_ack = game1053_correct("昨日二時間笑った", "いや、笑った")
game1053_remove_kanji_state = srv.experience_index.get("笑い") == ["昨日笑った"]
game1053_remove_fullwidth_ack = game1053_correct("昨日２時間笑った", "いや、笑った")
game1053_remove_fullwidth_state = srv.experience_index.get("笑い") == ["昨日笑った"]
game1053_adjunct_add_drop_ack = game1053_correct("昨日母と笑った", "いや、2時間笑った")
game1053_adjunct_add_drop_state = srv.experience_index.get("笑い") == ["昨日母と2時間笑った"]
game1053_adjunct_add_same_ack = game1053_correct("昨日母と笑った", "いや、母と2時間笑った")
game1053_adjunct_add_same_state = srv.experience_index.get("笑い") == ["昨日母と2時間笑った"]
game1053_adjunct_remove_drop_ack = game1053_correct("昨日母と2時間笑った", "いや、笑った")
game1053_adjunct_remove_drop_state = srv.experience_index.get("笑い") == ["昨日母と笑った"]
game1053_adjunct_remove_same_ack = game1053_correct("昨日母と2時間笑った", "いや、母と笑った")
game1053_adjunct_remove_same_state = srv.experience_index.get("笑い") == ["昨日母と笑った"]
game1053_adjunct_wrong_ack = game1053_correct("昨日母と2時間笑った", "いや、父と笑った")
game1053_adjunct_wrong_state = srv.experience_index.get("笑い") == ["昨日母と2時間笑った", "父と笑った"]
game1053_clock_add_ack = game1053_correct("昨日10時に笑った", "いや、2時間笑った")
game1053_clock_add_state = srv.experience_index.get("笑い") == ["昨日10時に2時間笑った"]
game1053_clock_remove_ack = game1053_correct("昨日10時に2時間笑った", "いや、笑った")
game1053_clock_remove_state = srv.experience_index.get("笑い") == ["昨日10時に笑った"]
game1053_wrong_time_ack = game1053_correct("昨日笑った", "いや、おととい2時間笑った")
game1053_wrong_time_state = srv.experience_index.get("笑い") == ["昨日笑った", "2日前2時間笑った"]
game1053_wrong_action_ack = game1053_correct("昨日笑った", "いや、2時間泣いた")
game1053_wrong_action_state = srv.experience_index.get("笑い") == ["昨日笑った"] and srv.experience_index.get("泣き") == ["2時間泣いた"]
game1053_future_ack = game1053_correct("明日笑う予定", "いや、2時間笑った")
game1053_future_state = srv.experience_index.get("笑い") == ["明日笑う予定", "2時間笑った"]
game1053_count_ack = game1053_correct("昨日笑った", "いや、3回笑った")
game1053_count_state = srv.experience_index.get("笑い") == ["昨日笑った"]
game1053_malformed_ack = game1053_correct("昨日笑った", "いや、十十時間笑った")
game1053_malformed_state = srv.experience_index.get("笑い") == ["昨日笑った"]
game1053_length_add_ack = game1053_correct("昨日泳いだ", "いや、25メートル泳いだ")
game1053_length_add_state = srv.experience_index.get("泳ぎ") == ["昨日25メートル泳いだ"]
game1053_length_remove_ack = game1053_correct("昨日25メートル泳いだ", "いや、泳いだ")
game1053_length_remove_state = srv.experience_index.get("泳ぎ") == ["昨日泳いだ"]
game1053_length_kanji_ack = game1053_correct("昨日泳いだ", "いや、二十メートル泳いだ")
game1053_length_kanji_state = srv.experience_index.get("泳ぎ") == ["昨日二十メートル泳いだ"]
game1053_length_fullwidth_ack = game1053_correct("昨日泳いだ", "いや、２５メートル泳いだ")
game1053_length_fullwidth_state = srv.experience_index.get("泳ぎ") == ["昨日２５メートル泳いだ"]
game1053_reset()
srv.experience_index.update(game1053_saved_index)
srv.knowledge_index.update(game1053_saved_knowledge)
game1053_parse_ok = all((
    srv.split_event_quantity_prefix("母と") == ("", "母と", ""),
    srv.split_event_quantity_prefix("母と2時間") == ("2時間", "母と", ""),
    srv.split_event_quantity_prefix("10時に") == ("", "10時に", ""),
))
game1053_ok = (
    game1053_add_state and game1053_remove_state and game1053_add_polite_state and game1053_remove_polite_state and game1053_add_time_state and game1053_add_fullwidth_state and game1053_add_minutes_state and game1053_remove_kanji_state and game1053_remove_fullwidth_state and game1053_adjunct_add_drop_state and game1053_adjunct_add_same_state and game1053_adjunct_remove_drop_state and game1053_adjunct_remove_same_state and game1053_adjunct_wrong_state and game1053_clock_add_state and game1053_clock_remove_state and game1053_wrong_time_state and game1053_wrong_action_state and game1053_future_state and game1053_count_state and game1053_malformed_state and game1053_length_add_state and game1053_length_remove_state and game1053_length_kanji_state and game1053_length_fullwidth_state and game1053_parse_ok
    and game1053_add_bare_query == "昨日2時間笑った。" and game1053_add_exact_query == "昨日2時間笑った。" and game1053_add_kanji_query == "昨日2時間笑った。" and game1053_add_fullwidth_query == "昨日2時間笑った。" and game1053_add_recall == "昨日2時間笑った。" and game1053_remove_query == "昨日笑った。" and game1053_remove_recall == "昨日笑った。"
    and game1053_add_ack == "はい。" and game1053_remove_ack == "はい。" and game1053_add_polite_ack == "はい。" and game1053_remove_polite_ack == "はい。" and game1053_add_time_ack == "はい。" and game1053_add_fullwidth_ack == "はい。" and game1053_add_minutes_ack == "はい。" and game1053_remove_kanji_ack == "はい。" and game1053_remove_fullwidth_ack == "はい。" and game1053_adjunct_add_drop_ack == "はい。" and game1053_adjunct_add_same_ack == "はい。" and game1053_adjunct_remove_drop_ack == "はい。" and game1053_adjunct_remove_same_ack == "はい。" and game1053_adjunct_wrong_ack == "はい。" and game1053_clock_add_ack == "はい。" and game1053_clock_remove_ack == "はい。" and game1053_wrong_time_ack == "はい。" and game1053_wrong_action_ack == "はい。" and game1053_future_ack == "はい。" and game1053_length_add_ack == "はい。" and game1053_length_remove_ack == "はい。" and game1053_length_kanji_ack == "はい。" and game1053_length_fullwidth_ack == "はい。"
    and game1053_malformed_ack.startswith("すみません")
)
print("game1053_intransitive_quantity_addrem_ok:", game1053_ok)

'''
s=s.replace(marker,fixture+marker,1)
p.write_text(s)
print('fixture1053 inserted')
