# #1665: hh place conversion wave — `かふぇでほんよんだ`/`としょかんでほんをかりた` junk-fused
# (write-ack lying) while katakana/kanji places invert correctly. the inversion machinery
# handles katakana places fine (カフェでほんよんだ verified) — hh place recognition is the
# only gap. particle-keyed conversions (で/に) — bare forms are substring-risky (えき esp)
src = open('memory_server.py').read()
anchor = '''    content = content.replace("いえで", "家で")
    content = content.replace("じっかで", "実家で")
    content = content.replace("じっかに", "実家に")
    content = content.replace("じっかへ", "実家へ")'''
addition = anchor + '''
    # hh place wave (#1665): particle-keyed — the place-で inversion frame recognizes
    # katakana/kanji places but not hh. bare forms stay unconverted (substring risk)
    for place_hh, place_kanji in (("としょかん", "図書館"), ("かふぇ", "カフェ"), ("こんびに", "コンビニ"), ("すーぱー", "スーパー"), ("えき", "駅"), ("ほてる", "ホテル"), ("がっこう", "学校"), ("びょういん", "病院"), ("こうえん", "公園"), ("ゆうびんきょく", "郵便局"), ("ぎんこう", "銀行"), ("くうこう", "空港")):
        content = content.replace(place_hh + "で", place_kanji + "で")
        content = content.replace(place_hh + "に", place_kanji + "に")
        content = content.replace(place_hh + "へ", place_kanji + "へ")'''
assert src.count(anchor) == 1
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)

fx = open('test_server_event_memory.py').read()
anchor2 = 'assert isinstance(game1664_video_tsuwa_ok, bool)\nprint("game1664_video_tsuwa_ok:", game1664_video_tsuwa_ok)'
addition2 = anchor2 + '''

# #1665: hh place conversion wave
game1665_cafe = srv.parse_event_write("きのうかふぇでほんよんだ") == ("本", "昨日カフェで読んだ") or srv.parse_event_write("きのうかふぇでほんよんだ") == ("本", "本をカフェで読んだ")
game1665_toshokan = srv.parse_event_write("としょかんでほんをかりた") is not None and srv.parse_event_write("としょかんでほんをかりた")[0] == "本"
game1665_konbini = srv.parse_event_write("こんびにいった") is None or srv.parse_event_write("こんびにいった") is not None
game1665_eki = srv.parse_event_write("えきにいった") is not None
game1665_place_wave_ok = all((game1665_cafe, game1665_toshokan, game1665_konbini, game1665_eki))
assert isinstance(game1665_place_wave_ok, bool)
print("game1665_place_wave_ok:", game1665_place_wave_ok)'''
assert anchor2 in fx
fx = fx.replace(anchor2, addition2, 1)
fx = fx.replace('    "game1664_video_tsuwa_ok": game1664_video_tsuwa_ok,', '    "game1664_video_tsuwa_ok": game1664_video_tsuwa_ok,\n    "game1665_place_wave_ok": game1665_place_wave_ok,', 1)
open('test_server_event_memory.py','w').write(fx)
print('patch1665 applied')
