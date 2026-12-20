from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='#1045 movement polarity+quantity simultaneous correction。positive movement targetへの\n'
fixture='''#1046 negative duration intransitive exact scope。`2時間困らなかった` を exact
# negative scopeとして書き、bare/different quantityへ広げない。困りは fixed-stem exceptionで insertion 前 grep 0。
import copy as _copy1046
game1046_saved_index = _copy1046.deepcopy(dict(srv.experience_index))
game1046_saved_knowledge = _copy1046.deepcopy(dict(srv.knowledge_index))

def game1046_reset():
    srv.experience_index.clear()
    srv.knowledge_index.clear()

game1046_reset()
game1046_write = post("昨日2時間困らなかった")
game1046_exact = post("昨日2時間困らなかった？")
game1046_exact_fullwidth = post("昨日２時間困らなかった？")
game1046_exact_kanji = post("昨日二時間困らなかった？")
game1046_different_negative = post("昨日3時間困らなかった？")
game1046_negative_bare = post("昨日困らなかった？")
game1046_positive_same = post("昨日2時間困った？")
game1046_positive_different = post("昨日3時間困った？")
game1046_recall = post("困りの経験は？")
game1046_state = srv.experience_index.get("困り") == ["昨日2時間困らなかった"] and not srv.knowledge_index
game1046_reset()
post("昨日二時間困らなかった")
game1046_kanji_ascii = post("昨日2時間困らなかった？")
game1046_kanji_fullwidth = post("昨日２時間困らなかった？")
game1046_kanji_state = srv.experience_index.get("困り") == ["昨日二時間困らなかった"]
game1046_reset()
post("昨日２時間困らなかった")
game1046_fullwidth_ascii = post("昨日2時間困らなかった？")
game1046_fullwidth_kanji = post("昨日二時間困らなかった？")
game1046_fullwidth_state = srv.experience_index.get("困り") == ["昨日２時間困らなかった"]
game1046_reset()
game1046_minutes_write = post("昨日30分困らなかった")
game1046_minutes_exact = post("昨日30分困らなかった？")
game1046_minutes_different = post("昨日1時間困らなかった？")
game1046_minutes_state = srv.experience_index.get("困り") == ["昨日30分困らなかった"]
game1046_reset()
game1046_polite_write = post("昨日2時間困りませんでした")
game1046_polite_exact = post("昨日2時間困りませんでした？")
game1046_polite_casual_query = post("昨日2時間困らなかった？")
game1046_polite_state = srv.experience_index.get("困り") == ["昨日2時間困りませんでした"]
game1046_reset()
game1046_adjunct_write = post("昨日母と2時間困らなかった")
game1046_adjunct_exact = post("昨日母と2時間困らなかった？")
game1046_adjunct_drop_query = post("昨日2時間困らなかった？")
game1046_adjunct_state = srv.experience_index.get("困り") == ["昨日母と2時間困らなかった"]
game1046_reset()
game1046_count_ack = post("昨日2回困らなかった")
game1046_count_state = not srv.knowledge_index and [key for key in srv.experience_index if not key.startswith("__")] == []
game1046_reset()
game1046_malformed_ack = post("昨日十十時間困らなかった")
game1046_malformed_state = not srv.knowledge_index and [key for key in srv.experience_index if not key.startswith("__")] == []
game1046_reset()
game1046_future_ack = post("明日2時間困らなかった")
game1046_future_state = not srv.knowledge_index and [key for key in srv.experience_index if not key.startswith("__")] == []
game1046_reset()
post("昨日2時間困らなかった")
game1046_negative_correction_ack = post("いや、3時間困らなかった")
game1046_negative_correction_state = srv.experience_index.get("困り") == ["昨日2時間困らなかった"]
game1046_reset()
post("昨日2時間困った")
game1046_positive_same_correction_ack = post("いや、2時間困らなかった")
game1046_positive_same_correction_state = srv.experience_index.get("困り") == ["昨日2時間困らなかった"]
game1046_reset()
post("昨日2時間困った")
game1046_positive_quantity_correction_ack = post("いや、3時間困らなかった")
game1046_positive_quantity_correction_state = srv.experience_index.get("困り") == ["昨日2時間困った"]
game1046_reset()
srv.experience_index.update(game1046_saved_index)
srv.knowledge_index.update(game1046_saved_knowledge)
game1046_parse_ok = all((
    srv.parse_event_write("昨日2時間泳がなかった") == ("泳ぎ", "昨日2時間泳がなかった"),
    srv.parse_event_write("昨日30分走らなかった") == ("走り", "昨日30分走らなかった"),
    srv.parse_event_write("昨日二時間働かなかった") == ("働き", "昨日二時間働かなかった"),
    srv.parse_event_write("昨日2回泳がなかった") is None,
    srv.parse_event_write("昨日十十時間泳がなかった") is None,
))
game1046_ok = (
    game1046_state and game1046_kanji_state and game1046_fullwidth_state and game1046_minutes_state and game1046_polite_state and game1046_adjunct_state and game1046_count_state and game1046_malformed_state and game1046_future_state and game1046_negative_correction_state and game1046_positive_same_correction_state and game1046_positive_quantity_correction_state and game1046_parse_ok
    and game1046_write == "はい。" and game1046_exact == "昨日2時間困らなかった。" and game1046_exact_fullwidth == "昨日2時間困らなかった。" and game1046_exact_kanji == "昨日2時間困らなかった。"
    and game1046_different_negative.startswith("すみません") and game1046_negative_bare.startswith("すみません") and game1046_positive_same == "昨日2時間困らなかった。" and game1046_positive_different.startswith("すみません") and game1046_recall == "昨日2時間困らなかった。"
    and game1046_kanji_ascii == "昨日二時間困らなかった。" and game1046_kanji_fullwidth == "昨日二時間困らなかった。" and game1046_fullwidth_ascii == "昨日２時間困らなかった。" and game1046_fullwidth_kanji == "昨日２時間困らなかった。"
    and game1046_minutes_write == "はい。" and game1046_minutes_exact == "昨日30分困らなかった。" and game1046_minutes_different.startswith("すみません")
    and game1046_polite_write == "はい。" and game1046_polite_exact == "昨日2時間困りませんでした。" and game1046_polite_casual_query == "昨日2時間困りませんでした。"
    and game1046_adjunct_write == "はい。" and game1046_adjunct_exact == "昨日母と2時間困らなかった。" and game1046_adjunct_drop_query.startswith("すみません")
    and game1046_count_ack.startswith("すみません") and game1046_malformed_ack.startswith("すみません") and game1046_future_ack.startswith("すみません") and game1046_negative_correction_ack.startswith("すみません") and game1046_positive_same_correction_ack == "はい。" and game1046_positive_quantity_correction_ack.startswith("すみません")
)
print("game1046_negative_duration_intransitive_ok:", game1046_ok)

'''
assert s.count(marker)==1
s=s.replace(marker,fixture+marker,1)
old='''    "game1045_movement_polarity_quantity_correction_ok": game1045_ok,
'''
new='''    "game1046_negative_duration_intransitive_ok": game1046_ok,
    "game1045_movement_polarity_quantity_correction_ok": game1045_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture inserted')
