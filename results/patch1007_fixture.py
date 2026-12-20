from pathlib import Path
path = Path('test_server_event_memory.py')
text = path.read_text()
old = '''print("game1006_excess_plain_entailment_ok:", game1006_ok)

print("game761_ok:", game761_ok)
'''
new = '''print("game1006_excess_plain_entailment_ok:", game1006_ok)


# #1007: wo-drop purpose movement — `映画見に行く` is object+masu-stem purpose, not a
# destination named `映画見`. split with the same stem lexicon as casual object futures,
# while lexical activity nouns (`お花見`/`お使い`) stay movement destinations
fallback1007 = "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。"
planless1007 = "その予定は覚えていません。"
post("明日白磁皿見に行く")
game1007_future_full = post("明日白磁皿を見に行く？")
game1007_future_fused = post("明日白磁皿見に行く？")
game1007_future_timeless = post("白磁皿を見に行く？")
game1007_future_plain_guard = post("明日白磁皿を見る？")
post("明日黒釉皿を見に行ってきます")
game1007_roundtrip_casual = post("明日黒釉皿を見に行ってくる？")
game1007_roundtrip_polite = post("明日黒釉皿を見に行ってきますか？")
game1007_roundtrip_fused = post("黒釉皿見に行ってくる？")
game1007_roundtrip_base_guard = post("明日黒釉皿を見に行く？")
post("昨日藍染反物見に行った")
game1007_past_full = post("昨日藍染反物を見に行った？")
game1007_past_fused = post("藍染反物見に行った？")
game1007_past_plain_guard = post("昨日藍染反物を見た？")
game1007_parse_ok = all((
    srv.parse_event_write("明日白磁皿見に行く") == ("白磁皿", "明日白磁皿を見に行く予定"),
    srv.parse_event_write("昨日藍染反物見に行った") == ("藍染反物", "昨日藍染反物を見に行った"),
    srv.parse_event_write("明日お花見に行く") == ("お花見", "明日お花見に行く予定"),
    srv.parse_event_write("明日お使いに行く") == ("お使い", "明日お使いに行く予定"),
    srv.parse_future_yesno_plan_query("明日白磁皿を見に行く？") == ("明日", "白磁皿", "見に行く"),
    srv.parse_future_yesno_plan_query("白磁皿見に行く？") == (None, "白磁皿", "見に行く"),
))
game1007_ok = (
    game1007_parse_ok
    and game1007_future_full == "はい。明日白磁皿を見に行く予定。"
    and game1007_future_fused == "はい。明日白磁皿を見に行く予定。"
    and game1007_future_timeless == "はい。明日白磁皿を見に行く予定。"
    and game1007_future_plain_guard == planless1007
    and game1007_roundtrip_casual == "はい。明日黒釉皿を見に行ってきます。"
    and game1007_roundtrip_polite == "はい。明日黒釉皿を見に行ってきます。"
    and game1007_roundtrip_fused == "はい。明日黒釉皿を見に行ってきます。"
    and game1007_roundtrip_base_guard == planless1007
    and game1007_past_full == "昨日藍染反物を見に行った。"
    and game1007_past_fused == "昨日藍染反物を見に行った。"
    and game1007_past_plain_guard == fallback1007
)
print("game1007_wodrop_purpose_movement_ok:", game1007_ok)

print("game761_ok:", game761_ok)
'''
assert text.count(old) == 1
text = text.replace(old, new)
old = '''    "game1006_excess_plain_entailment_ok": game1006_ok,
'''
new = '''    "game1006_excess_plain_entailment_ok": game1006_ok,
    "game1007_wodrop_purpose_movement_ok": game1007_ok,
'''
assert text.count(old) == 1
text = text.replace(old, new)
path.write_text(text)
print('patched')
