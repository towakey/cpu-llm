from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1039 malformed bare quantity correction guard。`十十` は valid numeralではないため、
'''
fixture='''#1040 valid non-length multi-kanji/fullwidth quantity。object counter/duration/volume が
# digit split/fake object ではなく quantity として分解され、bare/cross-notation query と correction へ届くことを pin。
# 検量珠/検査資料/検量茶は insertion 前 grep 0。泳ぎ/読みは fixed stem lexicon exception。
import copy as _copy1040
game1040_saved_index = _copy1040.deepcopy(dict(srv.experience_index))
game1040_saved_knowledge = _copy1040.deepcopy(dict(srv.knowledge_index))

def game1040_reset():
    srv.experience_index.clear()
    srv.knowledge_index.clear()

game1040_reset()
post("昨日検量珠を二十個買った")
game1040_counter_exact = post("昨日検量珠を二十個買った？")
game1040_counter_bare = post("昨日検量珠を買った？")
game1040_counter_cross = post("昨日検量珠を２０個買った？")
game1040_counter_different = post("昨日検量珠を2個買った？")
game1040_counter_recall = post("検量珠の経験は？")
game1040_counter_state = srv.experience_index.get("検量珠") == ["昨日検量珠を二十個買った"] and not srv.knowledge_index
game1040_reset()
post("昨日検量珠を二十個買った")
game1040_counter_correction_ack = post("いや、三十個買った")
game1040_counter_correction_state = srv.experience_index.get("検量珠") == ["昨日検量珠を三十個買った"] and len(srv.experience_index.get("__order__", [])) == 1
game1040_reset()
post("昨日検量珠を２個買った")
game1040_fullwidth_counter_bare = post("昨日検量珠を買った？")
game1040_fullwidth_counter_cross = post("昨日検量珠を2個買った？")
game1040_reset()
post("昨日検量珠を２個買った")
game1040_fullwidth_counter_correction_ack = post("いや、３個だけ")
game1040_fullwidth_counter_correction_state = srv.experience_index.get("検量珠") == ["昨日検量珠を３個買った"] and len(srv.experience_index.get("__order__", [])) == 1
game1040_reset()
post("昨日二十分泳いだ")
game1040_duration_bare = post("昨日泳いだ？")
game1040_duration_cross = post("昨日２０分泳いだ？")
game1040_duration_state = srv.experience_index.get("泳ぎ") == ["昨日二十分泳いだ"]
game1040_reset()
post("昨日二十分泳いだ")
game1040_duration_correction_ack = post("いや、３０分だけ")
game1040_duration_correction_state = srv.experience_index.get("泳ぎ") == ["昨日３０分泳いだ"] and len(srv.experience_index.get("__order__", [])) == 1
game1040_reset()
post("昨日検査資料を２時間読んだ")
game1040_object_duration_bare = post("昨日検査資料を読んだ？")
game1040_object_duration_cross = post("昨日検査資料を2時間読んだ？")
game1040_object_duration_state = srv.experience_index.get("検査資料") == ["昨日検査資料を２時間読んだ"]
game1040_reset()
post("昨日検査資料を２時間読んだ")
game1040_object_duration_correction_ack = post("いや、３時間だけ")
game1040_object_duration_correction_state = srv.experience_index.get("検査資料") == ["昨日検査資料を３時間読んだ"] and len(srv.experience_index.get("__order__", [])) == 1
game1040_reset()
post("昨日検量茶を二十杯飲んだ")
game1040_volume_bare = post("昨日検量茶を飲んだ？")
game1040_volume_cross = post("昨日検量茶を２０杯飲んだ？")
game1040_volume_state = srv.experience_index.get("検量茶") == ["昨日検量茶を二十杯飲んだ"]
game1040_reset()
game1040_objectless_counter_ack = post("昨日二十個買った")
game1040_objectless_counter_state = not srv.knowledge_index and [key for key in srv.experience_index if not key.startswith("__")] == []
game1040_reset()
game1040_fullwidth_objectless_counter_ack = post("昨日２個買った")
game1040_fullwidth_objectless_counter_state = not srv.knowledge_index and [key for key in srv.experience_index if not key.startswith("__")] == []
game1040_reset()
game1040_preobject_counter_ack = post("昨日二十冊本を読んだ")
game1040_preobject_counter_state = not srv.knowledge_index and [key for key in srv.experience_index if not key.startswith("__")] == []
game1040_reset()
srv.experience_index.update(game1040_saved_index)
srv.knowledge_index.update(game1040_saved_knowledge)
game1040_ok = (
    game1040_counter_state and game1040_counter_correction_state and game1040_fullwidth_counter_correction_state
    and game1040_duration_state and game1040_duration_correction_state and game1040_object_duration_state and game1040_object_duration_correction_state and game1040_volume_state
    and game1040_objectless_counter_state and game1040_fullwidth_objectless_counter_state and game1040_preobject_counter_state
    and game1040_counter_exact == "昨日検量珠を二十個買った。" and game1040_counter_bare == "昨日検量珠を二十個買った。" and game1040_counter_cross == "昨日検量珠を二十個買った。" and game1040_counter_recall == "昨日検量珠を二十個買った。"
    and game1040_fullwidth_counter_bare == "昨日検量珠を２個買った。" and game1040_fullwidth_counter_cross == "昨日検量珠を２個買った。"
    and game1040_duration_bare == "昨日二十分泳いだ。" and game1040_duration_cross == "昨日二十分泳いだ。"
    and game1040_object_duration_bare == "昨日検査資料を２時間読んだ。" and game1040_object_duration_cross == "昨日検査資料を２時間読んだ。"
    and game1040_volume_bare == "昨日検量茶を二十杯飲んだ。" and game1040_volume_cross == "昨日検量茶を二十杯飲んだ。"
    and game1040_counter_correction_ack == "はい。" and game1040_fullwidth_counter_correction_ack == "はい。" and game1040_duration_correction_ack == "はい。" and game1040_object_duration_correction_ack == "はい。"
    and game1040_counter_different.startswith("すみません") and game1040_objectless_counter_ack.startswith("すみません") and game1040_fullwidth_objectless_counter_ack.startswith("すみません") and game1040_preobject_counter_ack.startswith("すみません")
)
print("game1040_nonlength_notation_quantity_ok:", game1040_ok)

'''
assert s.count(marker)==1
s=s.replace(marker,fixture+marker,1)
old='''    "game1039_malformed_quantity_correction_ok": game1039_ok,
'''
new='''    "game1040_nonlength_notation_quantity_ok": game1040_ok,
    "game1039_malformed_quantity_correction_ok": game1039_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture inserted')
