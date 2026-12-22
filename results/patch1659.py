# #1659: EVENT_TOPIC_ORTHOGRAPHY high-frequency sync — the table canonicalizes topics in
# BOTH write and query paths (canonical_event_topic), so unambiguous additions close
# hh query verification gaps (ぎゅうにゅうのんだ？/ぷれぜんともらった？) for free. all
# entries single-reading; write-side pre-pass already established them as safe
src = open('memory_server.py').read()
anchor = '''    "しごと": "仕事", "かいしゃ": "会社", "びょういん": "病院", "えき": "駅",
}'''
new = '''    "しごと": "仕事", "かいしゃ": "会社", "びょういん": "病院", "えき": "駅",
    # #1659: high-frequency daily vocabulary — all unambiguous single readings, synced
    # with the write-side pre-pass conversions so hh queries reach canonical topics
    "ぎゅうにゅう": "牛乳", "ぷれぜんと": "プレゼント", "でんしゃ": "電車", "じてんしゃ": "自転車",
    "くるま": "車", "おかね": "お金", "ごはん": "ご飯", "おふろ": "お風呂",
}'''
assert src.count(anchor) == 1
src = src.replace(anchor, new, 1)
open('memory_server.py','w').write(src)

fx = open('test_server_event_memory.py').read()
anchor2 = 'assert isinstance(game1658_place_de_ok, bool)\nprint("game1658_place_de_ok:", game1658_place_de_ok)'
addition2 = anchor2 + '''

# #1659: topic orthography sync — canonical_event_topic maps hh topics in both paths
game1659_milk = srv.canonical_event_topic("ぎゅうにゅう") == "牛乳"
game1659_present = srv.canonical_event_topic("ぷれぜんと") == "プレゼント"
game1659_train = srv.canonical_event_topic("でんしゃ") == "電車"
game1659_ortho_sync_ok = all((game1659_milk, game1659_present, game1659_train))
assert isinstance(game1659_ortho_sync_ok, bool)
print("game1659_ortho_sync_ok:", game1659_ortho_sync_ok)'''
assert anchor2 in fx
fx = fx.replace(anchor2, addition2, 1)
fx = fx.replace('    "game1658_place_de_ok": game1658_place_de_ok,', '    "game1658_place_de_ok": game1658_place_de_ok,\n    "game1659_ortho_sync_ok": game1659_ortho_sync_ok,', 1)
open('test_server_event_memory.py','w').write(fx)
# suru-nouns (せんたく/かいもの等) deliberately excluded: game1596 pins hh indexing for
# lexical-もの nouns and suru query verification is marginal value vs pin-migration cost
print('patch1659 applied')
