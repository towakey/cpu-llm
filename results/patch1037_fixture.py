from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
anchor='''#1036 objectless suru length quantity。`20メートル確認した` は dual stem が drop-wo に
'''
fixture='''#1037 ni-drop movement length quantity。`20メートル観測塔行った` は quantity+destination が
# fused topic 化していた。explicit-particle movement と同じ canonical へ載せる。観測塔/測地塔は insertion 前 grep 0。
import copy as _copy1037
game1037_saved_index = _copy1037.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
game1037_write = post("昨日20メートル観測塔行った")
game1037_drop_exact = post("昨日20メートル観測塔行った？")
game1037_explicit_exact = post("昨日20メートル観測塔に行った？")
game1037_bare_drop = post("昨日観測塔行った？")
game1037_recall = post("観測塔の経験は？")
game1037_state = srv.experience_index.get("観測塔") == ["昨日20メートル観測塔に行った"] and "20メートル観測塔" not in srv.experience_index
srv.experience_index.clear()
game1037_kanji_write = post("昨日二十メートル観測塔行った")
game1037_kanji_ascii_exact = post("昨日20メートル観測塔行った？")
game1037_kanji_recall = post("観測塔の経験は？")
game1037_kanji_state = srv.experience_index.get("観測塔") == ["昨日二十メートル観測塔に行った"] and "二十メートル観測塔" not in srv.experience_index
srv.experience_index.clear()
game1037_fullwidth_write = post("昨日２０メートル観測塔行った")
game1037_fullwidth_ascii_exact = post("昨日20メートル観測塔行った？")
game1037_fullwidth_recall = post("観測塔の経験は？")
game1037_fullwidth_state = srv.experience_index.get("観測塔") == ["昨日２０メートル観測塔に行った"] and "２０メートル観測塔" not in srv.experience_index
srv.experience_index.clear()
post("昨日20メートル観測塔行った")
game1037_bare_correction_ack = post("いや、25メートルだけ")
game1037_bare_correction_recall = post("観測塔の経験は？")
game1037_bare_correction_state = srv.experience_index.get("観測塔") == ["昨日25メートル観測塔に行った"] and len(srv.experience_index.get("__order__", [])) == 1
srv.experience_index.clear()
game1037_future_write = post("明日20メートル測地塔行く")
game1037_future_bare_query = post("明日測地塔行く？")
game1037_future_recall = post("測地塔の経験は？")
game1037_future_state = srv.experience_index.get("測地塔") == ["明日20メートル測地塔に行く予定"] and "20メートル測地塔" not in srv.experience_index
srv.experience_index.clear()
game1037_negative_ack = post("昨日20メートル観測塔行かなかった")
game1037_negative_state = not srv.experience_index
srv.experience_index.clear()
game1037_malformed_ack = post("十十メートル観測塔行った")
game1037_malformed_state = not srv.experience_index
game1037_parse_ok = all((
    srv.parse_event_write("20メートル観測塔行った") == ("観測塔", "20メートル観測塔に行った"),
    srv.parse_event_write("昨日二十メートル観測塔行った") == ("観測塔", "昨日二十メートル観測塔に行った"),
    srv.parse_event_write("昨日２０メートル観測塔行った") == ("観測塔", "昨日２０メートル観測塔に行った"),
    srv.parse_event_write("明日20メートル測地塔行く") == ("測地塔", "明日20メートル測地塔に行く予定"),
    srv.parse_event_write("昨日20メートル観測塔行かなかった") is None,
    srv.parse_event_write_discourse("十十メートル観測塔行った") is None,
))
srv.experience_index.clear()
srv.experience_index.update(game1037_saved_index)
game1037_ok = (
    game1037_parse_ok
    and game1037_state and game1037_kanji_state and game1037_fullwidth_state and game1037_bare_correction_state and game1037_future_state
    and game1037_negative_state and game1037_malformed_state
    and game1037_write == "はい。" and game1037_drop_exact == "昨日20メートル観測塔に行った。" and game1037_explicit_exact == "昨日20メートル観測塔に行った。"
    and game1037_bare_drop == "昨日20メートル観測塔に行った。" and game1037_recall == "昨日20メートル観測塔に行った。"
    and game1037_kanji_write == "はい。" and game1037_kanji_ascii_exact == "昨日二十メートル観測塔に行った。" and game1037_kanji_recall == "昨日二十メートル観測塔に行った。"
    and game1037_fullwidth_write == "はい。" and game1037_fullwidth_ascii_exact == "昨日２０メートル観測塔に行った。" and game1037_fullwidth_recall == "昨日２０メートル観測塔に行った。"
    and game1037_bare_correction_ack == "はい。" and game1037_bare_correction_recall == "昨日25メートル観測塔に行った。"
    and game1037_future_write == "はい。" and game1037_future_bare_query == "はい。明日20メートル測地塔に行く予定。" and game1037_future_recall == "明日20メートル測地塔に行く予定。"
    and game1037_negative_ack.startswith("すみません") and game1037_malformed_ack.startswith("すみません")
)
print("game1037_nidrop_length_quantity_ok:", game1037_ok)

'''
assert s.count(anchor)==1
s=s.replace(anchor,fixture+anchor,1)
res_anchor='''    "game1036_suru_length_quantity_ok": game1036_ok,
'''
assert s.count(res_anchor)==1
s=s.replace(res_anchor,'    "game1037_nidrop_length_quantity_ok": game1037_ok,\n'+res_anchor,1)
p.write_text(s)
print('fixture inserted')
