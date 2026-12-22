# #1646: hh transport wave — Xのった highest-frequency daily movement. のった
# unambiguously 乗った. transport nouns convert for the kanji-keyed movement frame
src = open('memory_server.py').read()
old = '''    content = content.replace("のどかわいた", "喉が乾いた")
    content = content.replace("あたまいたかった", "頭痛かった")
    content = content.replace("あたまがいたかった", "頭が痛かった")'''
new = old + '''
    # hh transport (#1646): のった unambiguously 乗った — daily highest-frequency
    content = content.replace("のった", "乗った")
    content = content.replace("のりました", "乗りました")
    for hh_vehicle, kanji_vehicle in (("でんしゃ", "電車"), ("しんかんせん", "新幹線"), ("じてんしゃ", "自転車"), ("ひこうき", "飛行機"), ("たくしー", "タクシー"), ("ばす", "バス"), ("くるま", "車")):
        content = content.replace(hh_vehicle, kanji_vehicle)'''
assert src.count(old) == 1
src = src.replace(old, new, 1)
open('memory_server.py', 'w').write(src)

fx = open('test_server_event_memory.py').read()
anchor = 'assert isinstance(game1645_body_ok, bool)\nprint("game1645_body_ok:", game1645_body_ok)'
addition = anchor + '''

# #1646: hh transport wave
game1646_densha = srv.parse_event_write("きのうでんしゃのった") == ("電車", "昨日電車に乗った")
game1646_shinkansen = srv.parse_event_write("きのうしんかんせんのった") == ("新幹線", "昨日新幹線に乗った")
game1646_bus = srv.parse_event_write("きのうばすのった") == ("バス", "昨日バスに乗った")
game1646_transport_ok = all((game1646_densha, game1646_shinkansen, game1646_bus))
assert isinstance(game1646_transport_ok, bool)
print("game1646_transport_ok:", game1646_transport_ok)'''
assert anchor in fx
fx = fx.replace(anchor, addition, 1)
fx = fx.replace('    "game1645_body_ok": game1645_body_ok,', '    "game1645_body_ok": game1645_body_ok,\n    "game1646_transport_ok": game1646_transport_ok,', 1)
open('test_server_event_memory.py', 'w').write(fx)
print('patch1646 applied')
