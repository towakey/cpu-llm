from pathlib import Path
path = Path('test_server_event_memory.py')
text = path.read_text()
old = '''print("game1007_wodrop_purpose_movement_ok:", game1007_ok)

print("game761_ok:", game761_ok)
'''
new = '''print("game1007_wodrop_purpose_movement_ok:", game1007_ok)


# #1008: negative purpose movement — `映画見に行かなかった` has the same object boundary
# as the affirmative fused form. the negative query reparses through the write frame, so
# splitting the write canonicalizes both sides; lexical activity nouns stay unsplit
fallback1008 = "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。"
post("昨日砕氷船見に行かなかった")
game1008_casual_full = post("昨日砕氷船を見に行かなかった？")
game1008_casual_fused = post("昨日砕氷船見に行かなかった？")
game1008_casual_timeless = post("砕氷船見に行かなかった？")
game1008_polite_query = post("昨日砕氷船を見に行きませんでしたか？")
game1008_wrong_time = post("一昨日砕氷船を見に行かなかった？")
game1008_wrong_action = post("昨日砕氷船を食べに行かなかった？")
game1008_base_action_guard = post("昨日砕氷船を見なかった？")
game1008_positive_contradiction = post("昨日砕氷船を見に行った？")
post("昨日製氷皿見に行きませんでした")
game1008_polite_write_exact = post("昨日製氷皿を見に行きませんでしたか？")
game1008_polite_write_casual = post("昨日製氷皿見に行かなかった？")
post("昨日立ち飲みに行かなかった")
game1008_lexical_exact = post("昨日立ち飲みに行かなかった？")
game1008_parse_ok = all((
    srv.parse_event_write("昨日砕氷船見に行かなかった") == ("砕氷船", "昨日砕氷船を見に行かなかった"),
    srv.parse_event_write("昨日製氷皿見に行きませんでした") == ("製氷皿", "昨日製氷皿を見に行きませんでした"),
    srv.parse_event_write("昨日立ち飲みに行かなかった") == ("立ち飲み", "昨日立ち飲みに行かなかった"),
    srv.parse_negative_casual_event_query("砕氷船見に行かなかった？") == ("砕氷船", "昨日砕氷船を見に行かなかった", False),
))
game1008_ok = (
    game1008_parse_ok
    and game1008_casual_full == "昨日砕氷船を見に行かなかった。"
    and game1008_casual_fused == "昨日砕氷船を見に行かなかった。"
    and game1008_casual_timeless == "昨日砕氷船を見に行かなかった。"
    and game1008_polite_query == "昨日砕氷船を見に行かなかった。"
    and game1008_wrong_time == fallback1008
    and game1008_wrong_action == fallback1008
    and game1008_base_action_guard == fallback1008
    and game1008_positive_contradiction == "昨日砕氷船を見に行かなかった。"
    and game1008_polite_write_exact == "昨日製氷皿を見に行きませんでした。"
    and game1008_polite_write_casual == "昨日製氷皿を見に行きませんでした。"
    and game1008_lexical_exact == "昨日立ち飲みに行かなかった。"
)
print("game1008_negative_purpose_movement_ok:", game1008_ok)

print("game761_ok:", game761_ok)
'''
assert text.count(old) == 1
text = text.replace(old, new)
old = '''    "game1007_wodrop_purpose_movement_ok": game1007_ok,
'''
new = '''    "game1007_wodrop_purpose_movement_ok": game1007_ok,
    "game1008_negative_purpose_movement_ok": game1008_ok,
'''
assert text.count(old) == 1
text = text.replace(old, new)
path.write_text(text)
print('patched')
