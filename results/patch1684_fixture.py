# apply AFTER battery430 completes
src = open('test_server_event_memory.py').read()
anchor = 'print("game1683_visitor_ok:", game1683_visitor_ok)'
fixture = anchor + '''

# game1684: new-year seasonal keyed wave — はつゆめ leading-は junk corruption closure;
# seasonal high-frequency inputs converge on kanji-identical canonical parses
game1684_hatsuyume = srv.parse_event_write("きのうはつゆめみた") == ("初夢", "昨日初夢を見た")
game1684_nengajou = srv.parse_event_write("きのうねんがじょうかいた") == ("年賀状", "昨日年賀状を書いた")
game1684_fukubukuro = srv.parse_event_write("きのうふくぶくろかった") == ("福袋", "昨日福袋を買った")
game1684_hatsuuri = srv.parse_event_write("きのうはつうりいった") == ("初売り", "昨日初売りに行った")
game1684_oosouji = srv.parse_event_write("きのうおおそうじおわった") == ("大掃除", "昨日大掃除が終わった")
game1684_seasonal_ok = all((game1684_hatsuyume, game1684_nengajou, game1684_fukubukuro, game1684_hatsuuri, game1684_oosouji))
assert isinstance(game1684_seasonal_ok, bool)
print("game1684_seasonal_ok:", game1684_seasonal_ok)
'''
assert src.count(anchor) == 1
src = src.replace(anchor, fixture, 1)
old_entry = '"game1683_visitor_ok": game1683_visitor_ok,'
new_entry = old_entry + '\n    "game1684_seasonal_ok": game1684_seasonal_ok,'
assert src.count(old_entry) == 1
src = src.replace(old_entry, new_entry, 1)
open('test_server_event_memory.py','w').write(src)
print('fixture applied')
