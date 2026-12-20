from pathlib import Path
path = Path('test_server_event_memory.py')
text = path.read_text()
old = '''print("game1003_exact_casual_inverse_future_ok:", game1003_ok)

print("game761_ok:", game761_ok)
'''
new = '''print("game1003_exact_casual_inverse_future_ok:", game1003_ok)


# #1004: copula-event existence recall — `昨日収穫祭だった` is the same episodic
# occurrence asked by `収穫祭あった？`; the drop-form query canonicalizes to があった,
# so the matcher must bridge the copula surface instead of filtering the memory away
post("昨日収穫祭だった")
game1004_drop_query = post("昨日収穫祭あった？")
game1004_ga_query = post("昨日収穫祭があった？")
game1004_timeless_query = post("収穫祭あった？")
game1004_wrong_time = post("一昨日収穫祭あった？")
post("昨日餅つき会を確認した")
game1004_action_guard = post("昨日餅つき会あった？")
game1004_parse_ok = all((
    srv.parse_positive_casual_event_query("昨日収穫祭あった？") == ("収穫祭", "昨日収穫祭があった", True),
    srv.parse_positive_casual_event_query("収穫祭あった？") == ("収穫祭", "昨日収穫祭があった", False),
))
game1004_ok = (
    game1004_parse_ok
    and game1004_drop_query == "昨日収穫祭だった。"
    and game1004_ga_query == "昨日収穫祭だった。"
    and game1004_timeless_query == "昨日収穫祭だった。"
    and game1004_wrong_time == "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。"
    and game1004_action_guard == "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。"
)
print("game1004_copula_existence_query_ok:", game1004_ok)

print("game761_ok:", game761_ok)
'''
assert text.count(old) == 1
text = text.replace(old, new)
old = '''    "game1003_exact_casual_inverse_future_ok": game1003_ok,
'''
new = '''    "game1003_exact_casual_inverse_future_ok": game1003_ok,
    "game1004_copula_existence_query_ok": game1004_ok,
'''
assert text.count(old) == 1
text = text.replace(old, new)
path.write_text(text)
print('patched')
