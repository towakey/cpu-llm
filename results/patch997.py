from pathlib import Path

path = Path("test_server_event_memory.py")
text = path.read_text(encoding="utf-8")
old = '''print("game996_noun_list_retrieval_ok:", game996_ok)

print("game761_ok:", game761_ok)
'''
new = '''print("game996_noun_list_retrieval_ok:", game996_ok)


# #997: round-trip future movement — `明日乾物屋に行ってくる` / `行ってきます`
# were unwritten while the plain 行く frame already had write/query/cancel reachability
roundtrip_future_parse_ok = all((
    srv.parse_event_write("明日乾物屋に行ってくる") == ("乾物屋", "明日乾物屋に行ってくる予定"),
    srv.parse_event_write("明日乾物屋に行ってきます") == ("乾物屋", "明日乾物屋に行ってきます"),
    srv.parse_event_write("明日木工房行ってくる") == ("木工房", "明日木工房に行ってくる予定"),
    srv.parse_event_write("昨日乾物屋に行ってくる") is None,
))
post("明日乾物屋に行ってくる")
game997_yesno = post("明日乾物屋に行ってくる？")
srv.memory_state = None
game997_experience = post("乾物屋の経験は？")
post("明日乾物屋に行ってきます")
srv.memory_state = None
game997_polite_dedup = post("乾物屋の経験は？")
game997_cancel = post("やっぱり明日乾物屋に行かない")
game997_cancel_empty = srv.experience_index.get("乾物屋", []) == []
post("明日木工房行ってくる")
srv.memory_state = None
game997_nidrop_yesno = post("木工房に行ってくる？")
game997_absent = post("明日染物屋に行ってくる？")
game997_ok = (
    roundtrip_future_parse_ok
    and game997_yesno == "はい。明日乾物屋に行ってくる予定。"
    and game997_experience == "明日乾物屋に行ってくる予定。"
    and game997_polite_dedup == "明日乾物屋に行ってきます。"
    and game997_cancel == "はい。"
    and game997_cancel_empty
    and game997_nidrop_yesno == "はい。明日木工房に行ってくる予定。"
    and "染物屋" not in game997_absent
)
print("game997_roundtrip_future_movement_ok:", game997_ok)

print("game761_ok:", game761_ok)
'''
if old not in text:
    raise SystemExit("fixture insertion anchor not found")
text = text.replace(old, new, 1)
old = '''    "game996_noun_list_retrieval_ok": game996_ok,
'''
new = '''    "game996_noun_list_retrieval_ok": game996_ok,
    "game997_roundtrip_future_movement_ok": game997_ok,
'''
if old not in text:
    raise SystemExit("result insertion anchor not found")
text = text.replace(old, new, 1)
path.write_text(text, encoding="utf-8")
