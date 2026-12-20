from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='#1038 full-action movement length correction。`いや、25メートル観測台行った` が\n'
fixture='''#1039 malformed bare quantity correction guard。`十十` は valid numeralではないため、
# correction経由で malformed surfaceを作ったり count 0 deletion へ落ちたりしないことを pin。
# 計量紐/計測台/測点検/計量作業/算定本は insertion 前 grep 0。泳ぎ/読みは fixed stem lexicon exception。
import copy as _copy1039
game1039_saved_index = _copy1039.deepcopy(dict(srv.experience_index))
game1039_saved_knowledge = _copy1039.deepcopy(dict(srv.knowledge_index))

def game1039_reset():
    srv.experience_index.clear()
    srv.knowledge_index.clear()

game1039_reset()
post("昨日20メートル泳いだ")
game1039_len_intrans_ack = post("いや、十十メートルだけ")
game1039_len_intrans_state = srv.experience_index.get("泳ぎ") == ["昨日20メートル泳いだ"] and not srv.knowledge_index
game1039_reset()
post("昨日計量紐を20メートル買った")
game1039_len_object_ack = post("いや、十十メートルだった")
game1039_len_object_state = srv.experience_index.get("計量紐") == ["昨日計量紐を20メートル買った"] and not srv.knowledge_index
game1039_reset()
post("昨日20メートル測点検した")
game1039_len_suru_ack = post("いや、十十メートルだけ")
game1039_len_suru_state = srv.experience_index.get("測点検") == ["昨日20メートル測点検した"] and not srv.knowledge_index
game1039_reset()
post("昨日20メートル計測台行った")
game1039_len_move_ack = post("いや、十十メートルだけ")
game1039_len_move_state = srv.experience_index.get("計測台") == ["昨日20メートル計測台に行った"] and not srv.knowledge_index
game1039_reset()
post("昨日20メートル泳がなかった")
game1039_len_negative_ack = post("いや、十十メートルだけ")
game1039_len_negative_state = srv.experience_index.get("泳ぎ") == ["昨日20メートル泳がなかった"] and not srv.knowledge_index
game1039_reset()
post("昨日計量作業を20メートルした")
game1039_len_objectless_ack = post("いや、十十メートルした")
game1039_len_objectless_state = srv.experience_index.get("計量作業") == ["昨日計量作業を20メートルした"] and not srv.knowledge_index
game1039_reset()
post("昨日2回泳いだ")
game1039_bare_count_ack = post("いや、十十回だけ")
game1039_bare_count_state = srv.experience_index.get("泳ぎ") == ["昨日2回泳いだ"] and srv.experience_index.get("__counts__", {}).get("昨日2回泳いだ") == 2 and not srv.knowledge_index
game1039_reset()
post("昨日2回泳いだ")
game1039_suru_count_ack = post("いや、十十回した")
game1039_suru_count_state = srv.experience_index.get("泳ぎ") == ["昨日2回泳いだ"] and srv.experience_index.get("__counts__", {}).get("昨日2回泳いだ") == 2 and not srv.knowledge_index
game1039_reset()
post("昨日2回泳いだ")
game1039_yatta_count_ack = post("いや、十十回やった")
game1039_yatta_count_state = srv.experience_index.get("泳ぎ") == ["昨日2回泳いだ"] and srv.experience_index.get("__counts__", {}).get("昨日2回泳いだ") == 2 and not srv.knowledge_index
game1039_reset()
post("昨日2回計測台行った")
game1039_topic_count_ack = post("いや、計測台に行ったのは十十回だけ")
game1039_topic_count_state = srv.experience_index.get("計測台") == ["昨日2回計測台に行った"] and srv.experience_index.get("__counts__", {}).get("昨日2回計測台に行った") == 2 and not srv.knowledge_index
game1039_reset()
post("昨日5回泳いだ")
game1039_reduction_ack = post("いや、そのうち十十回違う")
game1039_reduction_state = srv.experience_index.get("泳ぎ") == ["昨日5回泳いだ"] and srv.experience_index.get("__counts__", {}).get("昨日5回泳いだ") == 5 and not srv.knowledge_index
game1039_reset()
post("昨日20メートル泳いだ")
game1039_valid_len_ack = post("いや、25メートルだけ")
game1039_valid_len_state = srv.experience_index.get("泳ぎ") == ["昨日25メートル泳いだ"]
game1039_reset()
post("昨日2回泳いだ")
game1039_valid_count_ack = post("いや、5回だけ")
game1039_valid_count_state = srv.experience_index.get("泳ぎ") == ["昨日2回泳いだ"] and srv.experience_index.get("__counts__", {}).get("昨日2回泳いだ") == 5
game1039_reset()
post("昨日2回泳いだ")
game1039_zero_count_ack = post("いや、0回だけ")
game1039_zero_count_state = not srv.experience_index.get("泳ぎ")
game1039_reset()
post("昨日2回計測台行った")
game1039_valid_topic_count_ack = post("いや、計測台に行ったのは5回だけ")
game1039_valid_topic_count_state = srv.experience_index.get("計測台") == ["昨日2回計測台に行った"] and srv.experience_index.get("__counts__", {}).get("昨日2回計測台に行った") == 5 and not srv.knowledge_index
game1039_reset()
post("昨日2回泳いだ")
game1039_unmatched_count_ack = post("いや、算定本を読んだのは5回だけ")
game1039_unmatched_count_state = srv.experience_index.get("泳ぎ") == ["昨日2回泳いだ"] and not srv.knowledge_index
game1039_reset()
srv.experience_index.update(game1039_saved_index)
srv.knowledge_index.update(game1039_saved_knowledge)
game1039_ok = (
    game1039_len_intrans_state and game1039_len_object_state and game1039_len_suru_state and game1039_len_move_state and game1039_len_negative_state and game1039_len_objectless_state
    and game1039_bare_count_state and game1039_suru_count_state and game1039_yatta_count_state and game1039_topic_count_state and game1039_reduction_state
    and game1039_valid_len_state and game1039_valid_count_state and game1039_zero_count_state and game1039_valid_topic_count_state and game1039_unmatched_count_state
    and game1039_len_intrans_ack.startswith("すみません") and game1039_len_object_ack.startswith("すみません") and game1039_len_suru_ack.startswith("すみません")
    and game1039_len_move_ack.startswith("すみません") and game1039_len_negative_ack.startswith("すみません") and game1039_len_objectless_ack.startswith("すみません")
    and game1039_bare_count_ack.startswith("すみません") and game1039_suru_count_ack.startswith("すみません") and game1039_yatta_count_ack.startswith("すみません")
    and game1039_topic_count_ack.startswith("すみません") and game1039_reduction_ack.startswith("すみません") and game1039_unmatched_count_ack.startswith("すみません")
    and game1039_valid_len_ack == "はい。" and game1039_valid_count_ack == "はい。" and game1039_zero_count_ack == "はい。" and game1039_valid_topic_count_ack == "はい。"
)
print("game1039_malformed_quantity_correction_ok:", game1039_ok)

'''
assert s.count(marker)==1
s=s.replace(marker,fixture+marker,1)
old='''    "game1038_movement_length_correction_ok": game1038_ok,
'''
new='''    "game1039_malformed_quantity_correction_ok": game1039_ok,
    "game1038_movement_length_correction_ok": game1038_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture inserted')
