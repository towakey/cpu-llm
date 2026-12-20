from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1064 positive-target polarity+quantity addition。bare positive targetへの quantity付き'''
assert s.count(marker)==1
fixture='''#1066 objectless negative input inheritance。`いや、3時間見なかった` が bare object targetの
# topicを引き継いで rewriteへ。映画は fixed stem lexicon noun例外。
import copy as _copy1066
game1066_saved_index = _copy1066.deepcopy(dict(srv.experience_index))
game1066_saved_knowledge = _copy1066.deepcopy(dict(srv.knowledge_index))

def game1066_reset():
    srv.experience_index.clear()
    srv.knowledge_index.clear()

def game1066_correct(base, correction):
    game1066_reset()
    post(base)
    return post(correction)

game1066_reset()
post("昨日映画を見なかった")
game1066_neg_ack = post("いや、3時間見なかった")
game1066_neg_query = post("昨日映画を3時間見なかった？")
game1066_neg_recall = post("映画の経験は？")
game1066_neg_state = srv.experience_index.get("映画") == ["昨日映画を3時間見なかった"]
game1066_pos_ack = game1066_correct("昨日映画を見た", "いや、3時間見なかった")
game1066_pos_state = srv.experience_index.get("映画") == ["昨日映画を3時間見なかった"]
game1066_adjunct_ack = game1066_correct("昨日母と映画を見なかった", "いや、3時間見なかった")
game1066_adjunct_state = srv.experience_index.get("映画") == ["昨日映画を母と3時間見なかった"]
game1066_clock_ack = game1066_correct("昨日10時に映画を見なかった", "いや、3時間見なかった")
game1066_clock_state = srv.experience_index.get("映画") == ["昨日10時に映画を3時間見なかった"]
game1066_minutes_ack = game1066_correct("昨日映画を見なかった", "いや、30分見なかった")
game1066_minutes_state = srv.experience_index.get("映画") == ["昨日映画を30分見なかった"]
game1066_time_ack = game1066_correct("昨日映画を見なかった", "いや、昨日3時間見なかった")
game1066_time_state = srv.experience_index.get("映画") == ["昨日映画を3時間見なかった"]
game1066_wrong_time_ack = game1066_correct("昨日映画を見なかった", "いや、おととい3時間見なかった")
game1066_wrong_time_state = srv.experience_index.get("映画") == ["昨日映画を見なかった"]
game1066_wrong_action_ack = game1066_correct("昨日映画を見なかった", "いや、3時間読まなかった")
game1066_wrong_action_state = srv.experience_index.get("映画") == ["昨日映画を見なかった"]
game1066_intransitive_action_ack = game1066_correct("昨日映画を見なかった", "いや、3時間困らなかった")
game1066_intransitive_action_state = srv.experience_index.get("映画") == ["昨日映画を見なかった"]
game1066_count_ack = game1066_correct("昨日映画を見なかった", "いや、3回見なかった")
game1066_count_state = srv.experience_index.get("映画") == ["昨日映画を見なかった"]
game1066_malformed_ack = game1066_correct("昨日映画を見なかった", "いや、十十時間見なかった")
game1066_malformed_state = srv.experience_index.get("映画") == ["昨日映画を見なかった"]
game1066_reset()
srv.experience_index.update(game1066_saved_index)
srv.knowledge_index.update(game1066_saved_knowledge)
game1066_ok = (
    game1066_neg_state and game1066_pos_state and game1066_adjunct_state and game1066_clock_state and game1066_minutes_state and game1066_time_state and game1066_wrong_time_state and game1066_wrong_action_state and game1066_intransitive_action_state and game1066_count_state and game1066_malformed_state
    and game1066_neg_query == "昨日映画を3時間見なかった。" and game1066_neg_recall == "昨日映画を3時間見なかった。"
    and game1066_neg_ack == "はい。" and game1066_pos_ack == "はい。" and game1066_adjunct_ack == "はい。" and game1066_clock_ack == "はい。" and game1066_minutes_ack == "はい。" and game1066_time_ack == "はい。"
    and game1066_wrong_time_ack.startswith("すみません") and game1066_wrong_action_ack.startswith("すみません") and game1066_intransitive_action_ack.startswith("すみません") and game1066_count_ack.startswith("すみません") and game1066_malformed_ack.startswith("すみません")
)
print("game1066_objectless_negative_inheritance_ok:", game1066_ok)

'''
s=s.replace(marker,fixture+marker,1)
key_marker='''    "game1064_positive_polarity_quantity_addition_ok": game1064_ok,'''
assert s.count(key_marker)==1
s=s.replace(key_marker,'''    "game1066_objectless_negative_inheritance_ok": game1066_ok,
'''+key_marker,1)
p.write_text(s)
print('fixture1066 inserted')
