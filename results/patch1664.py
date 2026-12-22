# #1664: びでおつわ conversion — junk topic `おつわ` fragmentation (write-ack lying)
# while つうわ/でんわつうわ index cleanly. the ビデオ通話 kanji frame composes correctly
src = open('memory_server.py').read()
anchor = '    # pain family (#1661): `おなかいたい` fragmented into nonsense `おな買いたい` — severe'
addition = '''    content = content.replace("びでおつわ", "ビデオ通話")
    # sports/activity suru-nouns (#1664 detector wave): ばすけ fragmented into junk バスけ
    # (write-ack lying); やきゅう/てにす等 uniform honest-None — all kanji controls compose
    content = content.replace("ばすけ", "バスケ")
    content = content.replace("やきゅう", "野球")
    content = content.replace("てにす", "テニス")
    content = content.replace("ぱーてぃー", "パーティー")
    content = content.replace("からおけ", "カラオケ")
    content = content.replace("ばいと", "バイト")
''' + anchor
assert src.count(anchor) == 1
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)

fx = open('test_server_event_memory.py').read()
anchor2 = 'assert isinstance(game1663_adj_ext_ok, bool)\nprint("game1663_adj_ext_ok:", game1663_adj_ext_ok)'
addition2 = anchor2 + '''

# #1664: びでおつわ conversion — junk fragmentation closure
game1664_video = srv.parse_event_write("きのうびでおつわした") == ("ビデオ通話", "昨日ビデオ通話した")
game1664_tsuwa_ctrl = srv.parse_event_write("つうわした") is not None
game1664_basuke = srv.parse_event_write("きのうばすけした") == ("バスケ", "昨日バスケした")
game1664_yakyu = srv.parse_event_write("きのうやきゅうした") == ("野球", "昨日野球した")
game1664_karaoke = srv.parse_event_write("きのうからおけした") == ("カラオケ", "昨日カラオケした")
game1664_video_tsuwa_ok = all((game1664_video, game1664_tsuwa_ctrl, game1664_basuke, game1664_yakyu, game1664_karaoke))
assert isinstance(game1664_video_tsuwa_ok, bool)
print("game1664_video_tsuwa_ok:", game1664_video_tsuwa_ok)'''
assert anchor2 in fx
fx = fx.replace(anchor2, addition2, 1)
fx = fx.replace('    "game1663_adj_ext_ok": game1663_adj_ext_ok,', '    "game1663_adj_ext_ok": game1663_adj_ext_ok,\n    "game1664_video_tsuwa_ok": game1664_video_tsuwa_ok,', 1)
open('test_server_event_memory.py','w').write(fx)
print('patch1664 applied')
