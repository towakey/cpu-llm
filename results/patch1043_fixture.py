from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1042 future ni-drop exact quantity query。`明日2時間予測台行く？` が
'''
fixture='''#1043 negative duration movement。`2時間否測台行かなかった` を exact negative scope
# として書き、bare/different quantity へ広げないことを pin。否測台は insertion 前 grep 0。
import copy as _copy1043
game1043_saved_index = _copy1043.deepcopy(dict(srv.experience_index))
game1043_saved_knowledge = _copy1043.deepcopy(dict(srv.knowledge_index))

def game1043_reset():
    srv.experience_index.clear()
    srv.knowledge_index.clear()

game1043_reset()
game1043_write = post("昨日2時間否測台行かなかった")
game1043_exact_drop = post("昨日2時間否測台行かなかった？")
game1043_exact_explicit = post("昨日2時間否測台に行かなかった？")
game1043_exact_fullwidth = post("昨日２時間否測台行かなかった？")
game1043_exact_kanji = post("昨日二時間否測台行かなかった？")
game1043_different_negative = post("昨日3時間否測台行かなかった？")
game1043_positive_same = post("昨日2時間否測台行った？")
game1043_positive_different = post("昨日3時間否測台行った？")
game1043_positive_bare = post("昨日否測台行った？")
game1043_negative_bare = post("昨日否測台行かなかった？")
game1043_recall = post("否測台の経験は？")
game1043_state = srv.experience_index.get("否測台") == ["昨日2時間否測台に行かなかった"] and "2時間否測台" not in srv.experience_index and not srv.knowledge_index
game1043_reset()
post("昨日二時間否測台行かなかった")
game1043_kanji_ascii = post("昨日2時間否測台行かなかった？")
game1043_kanji_fullwidth = post("昨日２時間否測台行かなかった？")
game1043_kanji_state = srv.experience_index.get("否測台") == ["昨日二時間否測台に行かなかった"]
game1043_reset()
post("昨日２時間否測台行かなかった")
game1043_fullwidth_ascii = post("昨日2時間否測台行かなかった？")
game1043_fullwidth_kanji = post("昨日二時間否測台行かなかった？")
game1043_fullwidth_state = srv.experience_index.get("否測台") == ["昨日２時間否測台に行かなかった"]
game1043_reset()
game1043_adjunct_write = post("昨日母と2時間否測台行かなかった")
game1043_adjunct_exact = post("昨日母と2時間否測台行かなかった？")
game1043_adjunct_state = srv.experience_index.get("否測台") == ["昨日母と2時間否測台に行かなかった"]
game1043_reset()
game1043_he_write = post("昨日2時間否測台へ行かなかった")
game1043_he_exact = post("昨日2時間否測台へ行かなかった？")
game1043_he_state = srv.experience_index.get("否測台") == ["昨日2時間否測台へ行かなかった"]
game1043_reset()
game1043_polite_write = post("昨日2時間否測台行きませんでした")
game1043_polite_exact = post("昨日2時間否測台行きませんでした？")
game1043_polite_casual_query = post("昨日2時間否測台行かなかった？")
game1043_reset()
game1043_minutes_write = post("昨日30分否測台行かなかった")
game1043_minutes_exact = post("昨日30分否測台行かなかった？")
game1043_minutes_state = srv.experience_index.get("否測台") == ["昨日30分否測台に行かなかった"]
game1043_reset()
post("昨日否測台行かなかった")
game1043_plain_ni_recall = post("否測台の経験は？")
game1043_plain_ni_exact = post("昨日否測台行かなかった？")
game1043_plain_ni_state = srv.experience_index.get("否測台") == ["昨日否測台に行かなかった"] and "行き" not in srv.experience_index
game1043_reset()
post("昨日20メートル否測台行かなかった")
game1043_length_recall = post("否測台の経験は？")
game1043_length_exact = post("昨日20メートル否測台行かなかった？")
game1043_length_state = srv.experience_index.get("否測台") == ["昨日20メートル否測台に行かなかった"] and "20メートル否測台" not in srv.experience_index
game1043_reset()
game1043_count_ack = post("昨日2回否測台行かなかった")
game1043_count_state = not srv.knowledge_index and [key for key in srv.experience_index if not key.startswith("__")] == []
game1043_reset()
game1043_malformed_ack = post("昨日十十時間否測台行かなかった")
game1043_malformed_state = not srv.knowledge_index and [key for key in srv.experience_index if not key.startswith("__")] == []
game1043_reset()
game1043_future_ack = post("明日2時間否測台行かなかった")
game1043_future_state = not srv.knowledge_index and [key for key in srv.experience_index if not key.startswith("__")] == []
game1043_reset()
post("昨日2時間否測台行った")
game1043_polarity_correction_ack = post("いや、2時間否測台行かなかった")
game1043_polarity_correction_state = srv.experience_index.get("否測台") == ["昨日2時間否測台に行かなかった"] and len(srv.experience_index.get("__order__", [])) == 1
game1043_reset()
post("昨日2時間否測台行かなかった")
game1043_quantity_correction_ack = post("いや、3時間否測台行かなかった")
game1043_quantity_correction_state = srv.experience_index.get("否測台") == ["昨日2時間否測台に行かなかった"] and len(srv.experience_index.get("__order__", [])) == 1
game1043_reset()
srv.experience_index.update(game1043_saved_index)
srv.knowledge_index.update(game1043_saved_knowledge)
game1043_ok = (
    game1043_state and game1043_kanji_state and game1043_fullwidth_state and game1043_adjunct_state and game1043_he_state and game1043_minutes_state and game1043_plain_ni_state and game1043_length_state
    and game1043_count_state and game1043_malformed_state and game1043_future_state and game1043_polarity_correction_state and game1043_quantity_correction_state
    and game1043_write == "はい。" and game1043_exact_drop == "昨日2時間否測台に行かなかった。" and game1043_exact_explicit == "昨日2時間否測台に行かなかった。" and game1043_exact_fullwidth == "昨日2時間否測台に行かなかった。" and game1043_exact_kanji == "昨日2時間否測台に行かなかった。"
    and game1043_different_negative.startswith("すみません") and game1043_positive_same == "昨日2時間否測台に行かなかった。" and game1043_positive_different.startswith("すみません") and game1043_positive_bare.startswith("すみません") and game1043_negative_bare.startswith("すみません") and game1043_recall == "昨日2時間否測台に行かなかった。"
    and game1043_kanji_ascii == "昨日二時間否測台に行かなかった。" and game1043_kanji_fullwidth == "昨日二時間否測台に行かなかった。" and game1043_fullwidth_ascii == "昨日２時間否測台に行かなかった。" and game1043_fullwidth_kanji == "昨日２時間否測台に行かなかった。"
    and game1043_adjunct_write == "はい。" and game1043_adjunct_exact == "昨日母と2時間否測台に行かなかった。" and game1043_he_write == "はい。" and game1043_he_exact == "昨日2時間否測台へ行かなかった。"
    and game1043_polite_write == "はい。" and game1043_polite_exact == "昨日2時間否測台に行きませんでした。" and game1043_polite_casual_query == "昨日2時間否測台に行きませんでした。"
    and game1043_minutes_write == "はい。" and game1043_minutes_exact == "昨日30分否測台に行かなかった。"
    and game1043_plain_ni_recall == "昨日否測台に行かなかった。" and game1043_plain_ni_exact == "昨日否測台に行かなかった。" and game1043_length_recall == "昨日20メートル否測台に行かなかった。" and game1043_length_exact == "昨日20メートル否測台に行かなかった。"
    and game1043_count_ack.startswith("すみません") and game1043_malformed_ack.startswith("すみません") and game1043_future_ack.startswith("すみません") and game1043_polarity_correction_ack == "はい。" and game1043_quantity_correction_ack.startswith("すみません")
)
print("game1043_negative_duration_movement_ok:", game1043_ok)

'''
assert s.count(marker)==1
s=s.replace(marker,fixture+marker,1)
old='''    "game1042_future_quantity_ni_query_ok": game1042_ok,
'''
new='''    "game1043_negative_duration_movement_ok": game1043_ok,
    "game1042_future_quantity_ni_query_ok": game1042_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture inserted')
