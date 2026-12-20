from pathlib import Path
p = Path("test_server_event_memory.py")
text = p.read_text()
anchor = "game1228_ok = all(("
fixture = '''# #1465: desire+issho-ni junk key — 母と一緒に泳ぎたい indexed under non-word `一緒`
# (write-ack lying: unreachable by 泳ぎたい？). togetherness adjunct is never the topic;
# episodic frames already key correctly under the stem
game1465_ok = all((
    srv.parse_event_write("母と一緒に泳ぎたい") == ("泳ぎ", "母と一緒に泳ぎたい"),
    srv.parse_event_write("一緒に泳ぎたい") == ("泳ぎ", "一緒に泳ぎたい"),
    srv.parse_event_write("友達と一緒に映画を見たい") is not None,
))
assert isinstance(game1465_ok, bool)
print("game1465_desire_issho_junk_key_ok:", game1465_ok)
game1228_ok = all(('''
assert text.count(anchor) == 1
text = text.replace(anchor, fixture, 1)
old_summary = '"game1464_quantity_aggregator_strip_ok": game1464_ok,'
new_summary = '"game1464_quantity_aggregator_strip_ok": game1464_ok,\n    "game1465_desire_issho_junk_key_ok": game1465_ok,'
assert text.count(old_summary) == 1
text = text.replace(old_summary, new_summary, 1)
p.write_text(text)
print("fixture inserted")
