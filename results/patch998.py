from pathlib import Path

path = Path("test_server_event_memory.py")
text = path.read_text(encoding="utf-8")
old = '''print("game997_roundtrip_future_movement_ok:", game997_ok)

print("game761_ok:", game761_ok)
'''
new = '''print("game997_roundtrip_future_movement_ok:", game997_ok)


# #998: polite future movement yes/no — `明日図書館に行きますか` was honest-None,
# and `行きます？` denied casual-canonical plans because the masu stem was absent.
# matching is exact-action equivalence (polite surface or casual+予定), not stem substring
polite_future_movement_parse_ok = all((
    srv.parse_future_yesno_plan_query("明日陶芸房に行きますか") == ("明日", "陶芸房", "行きます"),
    srv.parse_future_yesno_plan_query("明日蕎麦打ち場に行ってきますか") == ("明日", "蕎麦打ち場", "行ってきます"),
    srv.parse_future_yesno_plan_query("明日映画を見ますか") is None,
))
post("明日陶芸房に行く")
game998_cross_register = post("明日陶芸房に行きますか")
post("明日骨董市に行きます")
game998_exact_polite = post("明日骨董市に行きますか？")
post("明日蕎麦打ち場に行ってくる")
game998_roundtrip_cross = post("明日蕎麦打ち場に行ってきますか")
post("明日農産物直売所に行ってきます")
game998_roundtrip_polite = post("明日農産物直売所に行ってきますか？")
game998_wrong_action = post("明日陶芸房に帰りますか")
game998_wrong_object = post("明日骨董市に行ってきますか")
game998_ok = (
    polite_future_movement_parse_ok
    and game998_cross_register == "はい。明日陶芸房に行く予定。"
    and game998_exact_polite == "はい。明日骨董市に行きます。"
    and game998_roundtrip_cross == "はい。明日蕎麦打ち場に行ってくる予定。"
    and game998_roundtrip_polite == "はい。明日農産物直売所に行ってきます。"
    and game998_wrong_action == "その予定は覚えていません。"
    and game998_wrong_object == "その予定は覚えていません。"
)
print("game998_polite_future_movement_query_ok:", game998_ok)

print("game761_ok:", game761_ok)
'''
if old not in text:
    raise SystemExit("fixture insertion anchor not found")
text = text.replace(old, new, 1)
old = '''    "game997_roundtrip_future_movement_ok": game997_ok,
'''
new = '''    "game997_roundtrip_future_movement_ok": game997_ok,
    "game998_polite_future_movement_query_ok": game998_ok,
'''
if old not in text:
    raise SystemExit("result insertion anchor not found")
text = text.replace(old, new, 1)
path.write_text(text, encoding="utf-8")
