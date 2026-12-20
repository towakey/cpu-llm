from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1055 movement positive quantity addition/removal。explicit movement input限定で'''
assert s.count(marker)==1
fixture='''#1056 objectless suru/drop-wo duration write corruption fix。clock steal (`2時`+topic `間`)と
# quantity fragment stealを防ぎ、dual suruはsuru frame reparse、non-suru objectlessはhonest fallback。
# 確認/予約/練習/注文/映画は fixed stem lexicon nounで static grep 0にできない既存例外(#1036と同じクラス)。
import copy as _copy1056
game1056_saved_index = _copy1056.deepcopy(dict(srv.experience_index))
game1056_saved_knowledge = _copy1056.deepcopy(dict(srv.knowledge_index))

def game1056_reset():
    srv.experience_index.clear()
    srv.knowledge_index.clear()

def game1056_write(text):
    game1056_reset()
    return post(text)

game1056_reset()
game1056_write_ack = post("昨日2時間確認した")
game1056_write_state = srv.experience_index.get("確認") == ["昨日2時間確認した"]
game1056_exact_query = post("昨日2時間確認した？")
game1056_kanji_query = post("昨日二時間確認した？")
game1056_bare_query = post("昨日確認した？")
game1056_recall = post("確認の経験は？")
game1056_pseudo_topic = "間" not in srv.experience_index
game1056_half_ack = game1056_write("昨日3時間半確認した")
game1056_half_state = srv.experience_index.get("確認") == ["昨日3時間半確認した"] and "半" not in srv.experience_index
game1056_minutes_ack = game1056_write("昨日30分確認した")
game1056_minutes_state = srv.experience_index.get("確認") == ["昨日30分確認した"] and "3" not in srv.experience_index
game1056_kanji_ack = game1056_write("昨日二時間確認した")
game1056_kanji_state = srv.experience_index.get("確認") == ["昨日二時間確認した"]
game1056_fullwidth_ack = game1056_write("昨日２時間確認した")
game1056_fullwidth_state = srv.experience_index.get("確認") == ["昨日２時間確認した"]
game1056_renshu_ack = game1056_write("昨日30分練習した")
game1056_renshu_state = srv.experience_index.get("練習") == ["昨日30分練習した"]
game1056_yoyaku_ack = game1056_write("昨日3時間半予約した")
game1056_yoyaku_state = srv.experience_index.get("予約") == ["昨日3時間半予約した"]
game1056_chumon_ack = game1056_write("昨日2時間注文した")
game1056_chumon_state = srv.experience_index.get("注文") == ["昨日2時間注文した"]
game1056_polite_ack = game1056_write("昨日2時間確認しました")
game1056_polite_state = srv.experience_index.get("確認") == ["昨日2時間確認しました"]
game1056_nonsuru_ack = game1056_write("昨日2時間編んだ")
game1056_nonsuru_state = not srv.experience_index.get("間") and not srv.experience_index.get("2時間")
game1056_yatta_ack = game1056_write("昨日2時間やった")
game1056_yatta_state = not srv.experience_index.get("間") and not srv.experience_index.get("2時間")
game1056_object_ack = game1056_write("昨日2時間映画見た")
game1056_object_state = srv.experience_index.get("映画") == ["昨日映画を2時間見た"] and "間映画" not in srv.experience_index
game1056_object_query = post("昨日映画を2時間見た？")
game1056_clock_ack = game1056_write("昨日10時に確認した")
game1056_clock_state = srv.experience_index.get("確認") == ["昨日10時に確認した"]
game1056_length_ack = game1056_write("昨日20メートル確認した")
game1056_length_state = srv.experience_index.get("確認") == ["昨日20メートル確認した"]
game1056_count_ack = game1056_write("昨日3回確認した")
game1056_count_state = srv.experience_index.get("確認") == ["昨日3回確認した"]
game1056_reset()
srv.experience_index.update(game1056_saved_index)
srv.knowledge_index.update(game1056_saved_knowledge)
game1056_parse_ok = all((
    srv.parse_event_write("昨日2時間確認した") == ("確認", "昨日2時間確認した"),
    srv.parse_event_write("昨日3時間半確認した") == ("確認", "昨日3時間半確認した"),
    srv.parse_event_write("昨日30分確認した") == ("確認", "昨日30分確認した"),
    srv.parse_event_write("昨日2時間編んだ") is None,
))
game1056_ok = (
    game1056_write_state and game1056_half_state and game1056_minutes_state and game1056_kanji_state and game1056_fullwidth_state and game1056_renshu_state and game1056_yoyaku_state and game1056_chumon_state and game1056_polite_state and game1056_nonsuru_state and game1056_yatta_state and game1056_object_state and game1056_clock_state and game1056_length_state and game1056_count_state and game1056_pseudo_topic and game1056_parse_ok
    and game1056_exact_query == "昨日2時間確認した。" and game1056_kanji_query == "昨日2時間確認した。" and game1056_bare_query == "昨日2時間確認した。" and game1056_recall == "昨日2時間確認した。" and game1056_object_query == "昨日映画を2時間見た。"
    and game1056_write_ack == "はい。" and game1056_half_ack == "はい。" and game1056_minutes_ack == "はい。" and game1056_kanji_ack == "はい。" and game1056_fullwidth_ack == "はい。" and game1056_renshu_ack == "はい。" and game1056_yoyaku_ack == "はい。" and game1056_chumon_ack == "はい。" and game1056_polite_ack == "はい。" and game1056_clock_ack == "はい。" and game1056_length_ack == "はい。" and game1056_count_ack == "はい。"
)
print("game1056_suru_duration_write_ok:", game1056_ok)

'''
s=s.replace(marker,fixture+marker,1)
key_marker='''    "game1055_movement_quantity_addrem_ok": game1055_ok,'''
assert s.count(key_marker)==1
s=s.replace(key_marker,'''    "game1056_suru_duration_write_ok": game1056_ok,
'''+key_marker,1)
p.write_text(s)
print('fixture1056 inserted')
