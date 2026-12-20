from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='#1048 positive intransitive polarity+quantity simultaneous correction。positive duration targetへの\n'
fixture='''#1049 object negative duration exact scope。`2時間立体映画を見なかった` を exact
# negative scopeとして書き、bare/different quantityへ広げない。立体映画は insertion 前 grep 0。
import copy as _copy1049
game1049_saved_index = _copy1049.deepcopy(dict(srv.experience_index))
game1049_saved_knowledge = _copy1049.deepcopy(dict(srv.knowledge_index))

def game1049_reset():
    srv.experience_index.clear()
    srv.knowledge_index.clear()

game1049_reset()
game1049_write = post("昨日2時間立体映画を見なかった")
game1049_exact_lead = post("昨日2時間立体映画を見なかった？")
game1049_exact_canonical = post("昨日立体映画を2時間見なかった？")
game1049_negative_bare = post("昨日立体映画を見なかった？")
game1049_different_negative = post("昨日立体映画を3時間見なかった？")
game1049_positive_same = post("昨日立体映画を2時間見た？")
game1049_positive_different = post("昨日立体映画を3時間見た？")
game1049_recall = post("立体映画の経験は？")
game1049_state = srv.experience_index.get("立体映画") == ["昨日立体映画を2時間見なかった"] and len(srv.experience_index.get("__order__", [])) == 1
game1049_reset()
game1049_canonical_write = post("昨日立体映画を2時間見なかった")
game1049_canonical_state = srv.experience_index.get("立体映画") == ["昨日立体映画を2時間見なかった"]
game1049_reset()
game1049_kanji_write = post("昨日二時間立体映画を見なかった")
game1049_kanji_ascii = post("昨日立体映画を2時間見なかった？")
game1049_kanji_fullwidth = post("昨日２時間立体映画を見なかった？")
game1049_kanji_state = srv.experience_index.get("立体映画") == ["昨日立体映画を二時間見なかった"]
game1049_reset()
game1049_fullwidth_write = post("昨日２時間立体映画を見なかった")
game1049_fullwidth_ascii = post("昨日立体映画を2時間見なかった？")
game1049_fullwidth_kanji = post("昨日立体映画を二時間見なかった？")
game1049_fullwidth_state = srv.experience_index.get("立体映画") == ["昨日立体映画を２時間見なかった"]
game1049_reset()
game1049_minutes_write = post("昨日30分立体映画を見なかった")
game1049_minutes_exact = post("昨日立体映画を30分見なかった？")
game1049_minutes_different = post("昨日立体映画を1時間見なかった？")
game1049_minutes_state = srv.experience_index.get("立体映画") == ["昨日立体映画を30分見なかった"]
game1049_reset()
game1049_polite_write = post("昨日2時間立体映画を見ませんでした")
game1049_polite_exact = post("昨日立体映画を2時間見ませんでしたか")
game1049_polite_casual_query = post("昨日立体映画を2時間見なかった？")
game1049_polite_state = srv.experience_index.get("立体映画") == ["昨日立体映画を2時間見ませんでした"]
game1049_reset()
game1049_adjunct_write = post("昨日母と2時間立体映画を見なかった")
game1049_adjunct_exact = post("昨日母と立体映画を2時間見なかった？")
game1049_adjunct_state = srv.experience_index.get("立体映画") == ["昨日立体映画を母と2時間見なかった"]
game1049_reset()
game1049_adjunct_post_write = post("昨日母と立体映画を2時間見なかった")
game1049_adjunct_post_state = srv.experience_index.get("立体映画") == ["昨日立体映画を母と2時間見なかった"]
game1049_reset()
game1049_adjunct_lead_write = post("昨日2時間母と立体映画を見なかった")
game1049_adjunct_lead_state = srv.experience_index.get("立体映画") == ["昨日立体映画を母と2時間見なかった"]
game1049_reset()
game1049_ha_write = post("昨日立体映画は2時間見なかった")
game1049_ha_state = srv.experience_index.get("立体映画") == ["昨日立体映画を2時間見なかった"]
game1049_reset()
game1049_count_ack = post("昨日2回立体映画を見なかった")
game1049_count_state = not srv.knowledge_index and [key for key in srv.experience_index if not key.startswith("__")] == []
game1049_reset()
game1049_malformed_ack = post("昨日十十時間立体映画を見なかった")
game1049_malformed_state = not srv.knowledge_index and [key for key in srv.experience_index if not key.startswith("__")] == []
game1049_reset()
game1049_future_ack = post("明日2時間立体映画を見なかった")
game1049_future_state = not srv.knowledge_index and [key for key in srv.experience_index if not key.startswith("__")] == []
game1049_reset()
game1049_attributive_ack = post("昨日2時間の立体映画を見なかった")
game1049_attributive_state = not srv.knowledge_index and [key for key in srv.experience_index if not key.startswith("__")] == []
game1049_reset()
game1049_duplicate_ack = post("昨日2時間立体映画を2時間見なかった")
game1049_duplicate_state = not srv.knowledge_index and [key for key in srv.experience_index if not key.startswith("__")] == []
game1049_reset()
game1049_wodrop_ack = post("昨日2時間立体映画見なかった")
game1049_wodrop_state = not srv.knowledge_index and [key for key in srv.experience_index if not key.startswith("__")] == []
game1049_reset()
game1049_suru_ack = post("昨日2時間確認しなかった")
game1049_suru_state = not srv.knowledge_index and [key for key in srv.experience_index if not key.startswith("__")] == []
game1049_reset()
post("昨日2時間立体映画を見なかった")
game1049_negative_correction_ack = post("いや、3時間立体映画を見なかった")
game1049_negative_correction_state = srv.experience_index.get("立体映画") == ["昨日立体映画を2時間見なかった"]
game1049_reset()
post("昨日2時間立体映画を見なかった")
game1049_bare_correction_ack = post("いや、3時間だけ")
game1049_bare_correction_state = srv.experience_index.get("立体映画") == ["昨日立体映画を2時間見なかった"]
game1049_reset()
post("昨日2時間立体映画を見た")
game1049_positive_same_correction_ack = post("いや、2時間立体映画を見なかった")
game1049_positive_same_correction_state = srv.experience_index.get("立体映画") == ["昨日立体映画を2時間見なかった"]
game1049_reset()
post("昨日2時間立体映画を見た")
game1049_positive_quantity_correction_ack = post("いや、3時間立体映画を見なかった")
game1049_positive_quantity_correction_state = srv.experience_index.get("立体映画") == ["昨日立体映画を2時間見た"]
game1049_reset()
post("昨日2時間立体映画を見た")
game1049_positive_positive_correction_ack = post("いや、3時間立体映画を見た")
game1049_positive_positive_correction_state = srv.experience_index.get("立体映画") == ["昨日立体映画を3時間見た"]
game1049_reset()
srv.experience_index.update(game1049_saved_index)
srv.knowledge_index.update(game1049_saved_knowledge)
game1049_parse_ok = all((
    srv.parse_event_write("昨日2時間立体映画を見なかった") == ("立体映画", "昨日立体映画を2時間見なかった"),
    srv.parse_event_write("昨日立体映画を30分見なかった") == ("立体映画", "昨日立体映画を30分見なかった"),
    srv.parse_event_write("昨日母と2時間立体映画を見なかった") == ("立体映画", "昨日立体映画を母と2時間見なかった"),
    srv.parse_event_write("昨日2回立体映画を見なかった") is None,
    srv.parse_event_write("昨日十十時間立体映画を見なかった") is None,
    srv.parse_event_write("昨日2時間の立体映画を見なかった") is None,
    srv.parse_event_write("昨日2時間立体映画を2時間見なかった") is None,
))
game1049_ok = (
    game1049_state and game1049_canonical_state and game1049_kanji_state and game1049_fullwidth_state and game1049_minutes_state and game1049_polite_state and game1049_adjunct_state and game1049_adjunct_post_state and game1049_adjunct_lead_state and game1049_ha_state
    and game1049_count_state and game1049_malformed_state and game1049_future_state and game1049_attributive_state and game1049_duplicate_state and game1049_wodrop_state and game1049_suru_state
    and game1049_negative_correction_state and game1049_bare_correction_state and game1049_positive_same_correction_state and game1049_positive_quantity_correction_state and game1049_positive_positive_correction_state and game1049_parse_ok
    and game1049_write == "はい。" and game1049_exact_lead == "昨日立体映画を2時間見なかった。" and game1049_exact_canonical == "昨日立体映画を2時間見なかった。"
    and game1049_negative_bare.startswith("すみません") and game1049_different_negative.startswith("すみません") and game1049_positive_same == "昨日立体映画を2時間見なかった。" and game1049_positive_different.startswith("すみません") and game1049_recall == "昨日立体映画を2時間見なかった。"
    and game1049_canonical_write == "はい。" and game1049_kanji_write == "はい。" and game1049_kanji_ascii == "昨日立体映画を二時間見なかった。" and game1049_kanji_fullwidth == "昨日立体映画を二時間見なかった。"
    and game1049_fullwidth_write == "はい。" and game1049_fullwidth_ascii == "昨日立体映画を２時間見なかった。" and game1049_fullwidth_kanji == "昨日立体映画を２時間見なかった。"
    and game1049_minutes_write == "はい。" and game1049_minutes_exact == "昨日立体映画を30分見なかった。" and game1049_minutes_different.startswith("すみません")
    and game1049_polite_write == "はい。" and game1049_polite_exact == "昨日立体映画を2時間見ませんでした。" and game1049_polite_casual_query == "昨日立体映画を2時間見ませんでした。"
    and game1049_adjunct_write == "はい。" and game1049_adjunct_exact == "昨日立体映画を母と2時間見なかった。" and game1049_adjunct_post_write == "はい。" and game1049_adjunct_lead_write == "はい。" and game1049_ha_write == "はい。"
    and game1049_count_ack.startswith("すみません") and game1049_malformed_ack.startswith("すみません") and game1049_future_ack.startswith("すみません") and game1049_attributive_ack.startswith("すみません") and game1049_duplicate_ack.startswith("すみません") and game1049_wodrop_ack.startswith("すみません") and game1049_suru_ack.startswith("すみません")
    and game1049_negative_correction_ack.startswith("すみません") and game1049_bare_correction_ack.startswith("すみません") and game1049_positive_same_correction_ack == "はい。" and game1049_positive_quantity_correction_ack.startswith("すみません") and game1049_positive_positive_correction_ack == "はい。"
)
print("game1049_object_negative_duration_ok:", game1049_ok)

'''
assert s.count(marker)==1
s=s.replace(marker,fixture+marker,1)
old='''    "game1048_positive_intransitive_polarity_quantity_correction_ok": game1048_ok,
'''
new='''    "game1049_object_negative_duration_ok": game1049_ok,
    "game1048_positive_intransitive_polarity_quantity_correction_ok": game1048_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture inserted')
