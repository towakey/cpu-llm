from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1053 intransitive positive quantity addition/removal。correction contextでは
'''
assert s.count(marker)==1
fixture='''#1054 object positive quantity addition/removal。objectless inputは target object topicを引き継ぎ、
# explicit object inputは topic一致だけ replacement。長編映画/梱包紐は insertion 前 grep 0。
import copy as _copy1054
game1054_saved_index = _copy1054.deepcopy(dict(srv.experience_index))
game1054_saved_knowledge = _copy1054.deepcopy(dict(srv.knowledge_index))

def game1054_reset():
    srv.experience_index.clear()
    srv.knowledge_index.clear()

def game1054_correct(base, correction):
    game1054_reset()
    post(base)
    return post(correction)

game1054_reset()
post("昨日長編映画を見た")
game1054_add_ack = post("いや、2時間見た")
game1054_add_bare_query = post("昨日長編映画を見た？")
game1054_add_exact_query = post("昨日長編映画を2時間見た？")
game1054_add_kanji_query = post("昨日長編映画を二時間見た？")
game1054_add_recall = post("長編映画の経験は？")
game1054_add_state = srv.experience_index.get("長編映画") == ["昨日長編映画を2時間見た"]
game1054_add_explicit_ack = game1054_correct("昨日長編映画を見た", "いや、2時間長編映画を見た")
game1054_add_explicit_state = srv.experience_index.get("長編映画") == ["昨日長編映画を2時間見た"]
game1054_add_canonical_ack = game1054_correct("昨日長編映画を見た", "いや、長編映画を2時間見た")
game1054_add_canonical_state = srv.experience_index.get("長編映画") == ["昨日長編映画を2時間見た"]
game1054_add_polite_ack = game1054_correct("昨日長編映画を見た", "いや、2時間見ました")
game1054_add_polite_state = srv.experience_index.get("長編映画") == ["昨日長編映画を2時間見ました"]
game1054_remove_explicit_ack = game1054_correct("昨日長編映画を2時間見た", "いや、長編映画を見た")
game1054_remove_explicit_state = srv.experience_index.get("長編映画") == ["昨日長編映画を見た"]
game1054_remove_objectless_ack = game1054_correct("昨日長編映画を2時間見た", "いや、見た")
game1054_remove_query = post("昨日長編映画を見た？")
game1054_remove_recall = post("長編映画の経験は？")
game1054_remove_objectless_state = srv.experience_index.get("長編映画") == ["昨日長編映画を見た"]
game1054_remove_polite_ack = game1054_correct("昨日長編映画を2時間見た", "いや、見ました")
game1054_remove_polite_state = srv.experience_index.get("長編映画") == ["昨日長編映画を見ました"]
game1054_add_time_ack = game1054_correct("昨日長編映画を見た", "いや、昨日2時間見た")
game1054_add_time_state = srv.experience_index.get("長編映画") == ["昨日長編映画を2時間見た"]
game1054_add_fullwidth_ack = game1054_correct("昨日長編映画を見た", "いや、２時間見た")
game1054_add_fullwidth_state = srv.experience_index.get("長編映画") == ["昨日長編映画を２時間見た"]
game1054_add_minutes_ack = game1054_correct("昨日長編映画を見た", "いや、30分見た")
game1054_add_minutes_state = srv.experience_index.get("長編映画") == ["昨日長編映画を30分見た"]
game1054_remove_kanji_ack = game1054_correct("昨日長編映画を二時間見た", "いや、見た")
game1054_remove_kanji_state = srv.experience_index.get("長編映画") == ["昨日長編映画を見た"]
game1054_remove_fullwidth_ack = game1054_correct("昨日長編映画を２時間見た", "いや、見た")
game1054_remove_fullwidth_state = srv.experience_index.get("長編映画") == ["昨日長編映画を見た"]
game1054_adjunct_add_drop_ack = game1054_correct("昨日母と長編映画を見た", "いや、2時間見た")
game1054_adjunct_add_drop_state = srv.experience_index.get("長編映画") == ["昨日長編映画を母と2時間見た"]
game1054_adjunct_add_same_ack = game1054_correct("昨日母と長編映画を見た", "いや、母と2時間見た")
game1054_adjunct_add_same_state = srv.experience_index.get("長編映画") == ["昨日長編映画を母と2時間見た"]
game1054_adjunct_remove_drop_ack = game1054_correct("昨日母と長編映画を2時間見た", "いや、見た")
game1054_adjunct_remove_drop_state = srv.experience_index.get("長編映画") == ["昨日長編映画を母と見た"]
game1054_adjunct_remove_same_ack = game1054_correct("昨日母と長編映画を2時間見た", "いや、母と見た")
game1054_adjunct_remove_same_state = srv.experience_index.get("長編映画") == ["昨日長編映画を母と見た"]
game1054_adjunct_canonical_ack = game1054_correct("昨日母と長編映画を見た", "いや、長編映画を母と2時間見た")
game1054_adjunct_canonical_state = srv.experience_index.get("長編映画") == ["昨日長編映画を母と2時間見た"]
game1054_adjunct_wrong_ack = game1054_correct("昨日母と長編映画を2時間見た", "いや、父と見た")
game1054_adjunct_wrong_state = srv.experience_index.get("長編映画") == ["昨日長編映画を母と2時間見た"] and srv.experience_index.get("見") == ["父と見た"]
game1054_clock_add_ack = game1054_correct("昨日10時に長編映画を見た", "いや、2時間見た")
game1054_clock_add_state = srv.experience_index.get("長編映画") == ["昨日10時に長編映画を2時間見た"]
game1054_clock_remove_ack = game1054_correct("昨日10時に長編映画を2時間見た", "いや、見た")
game1054_clock_remove_state = srv.experience_index.get("長編映画") == ["昨日10時に長編映画を見た"]
game1054_wrong_time_ack = game1054_correct("昨日長編映画を見た", "いや、おととい2時間見た")
game1054_wrong_time_state = srv.experience_index.get("長編映画") == ["昨日長編映画を見た"] and srv.experience_index.get("見") == ["2日前2時間見た"]
game1054_wrong_object_ack = game1054_correct("昨日長編映画を見た", "いや、2時間短篇映画を見た")
game1054_wrong_object_state = srv.experience_index.get("長編映画") == ["昨日長編映画を見た"] and srv.experience_index.get("短篇映画") == ["短篇映画を2時間見た"]
game1054_wrong_action_ack = game1054_correct("昨日長編映画を見た", "いや、2時間長編映画を売った")
game1054_wrong_action_state = srv.experience_index.get("長編映画") == ["昨日長編映画を見た", "長編映画を2時間売った"]
game1054_future_ack = game1054_correct("明日長編映画を見る予定", "いや、2時間見た")
game1054_future_state = srv.experience_index.get("長編映画") == ["明日長編映画を見る予定"] and srv.experience_index.get("見") == ["2時間見た"]
game1054_count_ack = game1054_correct("昨日長編映画を見た", "いや、3回見た")
game1054_count_state = srv.experience_index.get("長編映画") == ["昨日長編映画を見た"]
game1054_count_remove_ack = game1054_correct("昨日長編映画を3回見た", "いや、見た")
game1054_count_remove_state = srv.experience_index.get("長編映画") == ["昨日長編映画を3回見た"] and srv.experience_index.get("見") == ["見た"]
game1054_malformed_ack = game1054_correct("昨日長編映画を見た", "いや、十十時間見た")
game1054_malformed_state = srv.experience_index.get("長編映画") == ["昨日長編映画を見た"]
game1054_length_add_ack = game1054_correct("昨日梱包紐を買った", "いや、2メートル買った")
game1054_length_add_state = srv.experience_index.get("梱包紐") == ["昨日梱包紐を2メートル買った"]
game1054_length_remove_ack = game1054_correct("昨日梱包紐を2メートル買った", "いや、買った")
game1054_length_remove_state = srv.experience_index.get("梱包紐") == ["昨日梱包紐を買った"]
game1054_length_explicit_ack = game1054_correct("昨日梱包紐を買った", "いや、梱包紐を2メートル買った")
game1054_length_explicit_state = srv.experience_index.get("梱包紐") == ["昨日梱包紐を2メートル買った"]
game1054_counter_add_ack = game1054_correct("昨日梱包紐を買った", "いや、2個買った")
game1054_counter_add_state = srv.experience_index.get("梱包紐") == ["昨日梱包紐を2個買った"]
game1054_counter_remove_ack = game1054_correct("昨日梱包紐を2個買った", "いや、買った")
game1054_counter_remove_state = srv.experience_index.get("梱包紐") == ["昨日梱包紐を買った"]
game1054_reset()
srv.experience_index.update(game1054_saved_index)
srv.knowledge_index.update(game1054_saved_knowledge)
game1054_parse_ok = all((
    srv.quantity_corrected_object_event("長編映画", "昨日長編映画を見た", "", "2時間", "見た") == "昨日長編映画を2時間見た",
    srv.quantity_corrected_object_event("長編映画", "昨日長編映画を2時間見た", "", "", "見た") == "昨日長編映画を見た",
))
game1054_ok = (
    game1054_add_state and game1054_add_explicit_state and game1054_add_canonical_state and game1054_add_polite_state and game1054_remove_explicit_state and game1054_remove_objectless_state and game1054_remove_polite_state and game1054_add_time_state and game1054_add_fullwidth_state and game1054_add_minutes_state and game1054_remove_kanji_state and game1054_remove_fullwidth_state and game1054_adjunct_add_drop_state and game1054_adjunct_add_same_state and game1054_adjunct_remove_drop_state and game1054_adjunct_remove_same_state and game1054_adjunct_canonical_state and game1054_adjunct_wrong_state and game1054_clock_add_state and game1054_clock_remove_state and game1054_wrong_time_state and game1054_wrong_object_state and game1054_wrong_action_state and game1054_future_state and game1054_count_state and game1054_count_remove_state and game1054_malformed_state and game1054_length_add_state and game1054_length_remove_state and game1054_length_explicit_state and game1054_counter_add_state and game1054_counter_remove_state and game1054_parse_ok
    and game1054_add_bare_query == "昨日長編映画を2時間見た。" and game1054_add_exact_query == "昨日長編映画を2時間見た。" and game1054_add_kanji_query == "昨日長編映画を2時間見た。" and game1054_add_recall == "昨日長編映画を2時間見た。" and game1054_remove_query == "昨日長編映画を見た。" and game1054_remove_recall == "昨日長編映画を見た。"
    and game1054_add_ack == "はい。" and game1054_add_explicit_ack == "はい。" and game1054_add_canonical_ack == "はい。" and game1054_add_polite_ack == "はい。" and game1054_remove_explicit_ack == "はい。" and game1054_remove_objectless_ack == "はい。" and game1054_remove_polite_ack == "はい。" and game1054_add_time_ack == "はい。" and game1054_add_fullwidth_ack == "はい。" and game1054_add_minutes_ack == "はい。" and game1054_remove_kanji_ack == "はい。" and game1054_remove_fullwidth_ack == "はい。" and game1054_adjunct_add_drop_ack == "はい。" and game1054_adjunct_add_same_ack == "はい。" and game1054_adjunct_remove_drop_ack == "はい。" and game1054_adjunct_remove_same_ack == "はい。" and game1054_adjunct_canonical_ack == "はい。" and game1054_adjunct_wrong_ack == "はい。" and game1054_clock_add_ack == "はい。" and game1054_clock_remove_ack == "はい。" and game1054_wrong_time_ack == "はい。" and game1054_wrong_object_ack == "はい。" and game1054_wrong_action_ack == "はい。" and game1054_future_ack == "はい。" and game1054_length_add_ack == "はい。" and game1054_length_remove_ack == "はい。" and game1054_length_explicit_ack == "はい。" and game1054_counter_add_ack == "はい。" and game1054_counter_remove_ack == "はい。"
    and game1054_malformed_ack.startswith("すみません")
)
print("game1054_object_quantity_addrem_ok:", game1054_ok)

'''
s=s.replace(marker,fixture+marker,1)
p.write_text(s)
print('fixture1054 inserted')
