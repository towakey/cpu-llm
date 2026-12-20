from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1022 length quantity unit coverage。`25メートル泳いだ` は unit gap で
'''
entry='''#1023 positive-to-positive intransitive quantity correction。同じ action/時間/ adjunct の
# live target だけ quantity slot を replace する。mismatch action/time は既存 correction-write
# fallback contract のまま本 fixture では扱わない。
import copy as _copy1023
game1023_saved_index = _copy1023.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
post("昨日25メートル泳いだ")
game1023_full_ack = post("いや、50メートル泳いだ")
game1023_full_new = post("昨日50メートル泳いだ？")
game1023_full_old = post("昨日25メートル泳いだ？")
game1023_full_timeless = post("50メートル泳いだ？")
game1023_full_state = srv.experience_index.get("泳ぎ") == ["昨日50メートル泳いだ"]
srv.experience_index.clear()
post("昨日25メートル泳いだ")
game1023_bare_ack = post("いや、50メートルだけ")
game1023_bare_new = post("昨日50メートル泳いだ？")
game1023_bare_state = srv.experience_index.get("泳ぎ") == ["昨日50メートル泳いだ"]
srv.experience_index.clear()
post("昨日25m泳いだ")
game1023_m_ack = post("いや、50mだった")
game1023_m_new = post("昨日50m泳いだ？")
game1023_m_state = srv.experience_index.get("泳ぎ") == ["昨日50m泳いだ"]
srv.experience_index.clear()
post("昨日25メートル泳いだ")
game1023_time_ack = post("いや、昨日50メートル泳いだ")
game1023_time_new = post("昨日50メートル泳いだ？")
game1023_time_state = srv.experience_index.get("泳ぎ") == ["昨日50メートル泳いだ"]
srv.experience_index.clear()
post("昨日母と25メートル泳いだ")
game1023_adjunct_ack = post("いや、50メートル泳いだ")
game1023_adjunct_new = post("昨日母と50メートル泳いだ？")
game1023_adjunct_bare = post("昨日50メートル泳いだ？")
game1023_adjunct_state = srv.experience_index.get("泳ぎ") == ["昨日母と50メートル泳いだ"]
srv.experience_index.clear()
post("昨日25メートル泳げた")
game1023_potential_ack = post("いや、50メートル泳げた")
game1023_potential_new = post("昨日50メートル泳げた？")
game1023_potential_plain = post("昨日50メートル泳いだ？")
game1023_potential_state = srv.experience_index.get("泳ぎ") == ["昨日50メートル泳げた"]
srv.experience_index.clear()
post("昨日3分間泳いだ")
game1023_duration_ack = post("いや、1時間泳いだ")
game1023_duration_new = post("昨日1時間泳いだ？")
game1023_duration_old = post("昨日3分間泳いだ？")
game1023_duration_state = srv.experience_index.get("泳ぎ") == ["昨日1時間泳いだ"]
srv.experience_index.clear()
srv.experience_index.update(game1023_saved_index)
game1023_ok = (
    game1023_full_state
    and game1023_bare_state
    and game1023_m_state
    and game1023_time_state
    and game1023_adjunct_state
    and game1023_potential_state
    and game1023_duration_state
    and game1023_full_ack == "はい。"
    and game1023_full_new == "昨日50メートル泳いだ。"
    and game1023_full_old == "昨日50メートル泳いだ。"
    and game1023_full_timeless == "昨日50メートル泳いだ。"
    and game1023_bare_ack == "はい。"
    and game1023_bare_new == "昨日50メートル泳いだ。"
    and game1023_m_ack == "はい。"
    and game1023_m_new == "昨日50m泳いだ。"
    and game1023_time_ack == "はい。"
    and game1023_time_new == "昨日50メートル泳いだ。"
    and game1023_adjunct_ack == "はい。"
    and game1023_adjunct_new == "昨日母と50メートル泳いだ。"
    and game1023_adjunct_bare == "昨日母と50メートル泳いだ。"
    and game1023_potential_ack == "はい。"
    and game1023_potential_new == "昨日50メートル泳げた。"
    and game1023_potential_plain == "昨日50メートル泳げた。"
    and game1023_duration_ack == "はい。"
    and game1023_duration_new == "昨日1時間泳いだ。"
    and game1023_duration_old == "昨日1時間泳いだ。"
)
print("game1023_quantity_correction_ok:", game1023_ok)

'''
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
old='''    "game1022_length_quantity_ok": game1022_ok,
'''
new='''    "game1023_quantity_correction_ok": game1023_ok,
    "game1022_length_quantity_ok": game1022_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture patched')
