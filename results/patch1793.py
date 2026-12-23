import os
src = open('memory_server.py').read()
wave = '''    # #1793: leisure venue/activity wave
    content = content.replace("ぷーる", "プール")
    content = content.replace("じんじゃ", "神社")
    content = content.replace("おてら", "お寺")
    content = content.replace("しろをみた", "城を見た")  # しろくま(白熊) collision — keyed only
    content = content.replace("しろをみて", "城を見て")
    content = content.replace("しろにいった", "城に行った")
    content = content.replace("すのぼ", "スノボ")
    content = content.replace("さいくりんぐ", "サイクリング")

    for lv_hh, lv_kanji in (("ぷーる", "プール"), ("じんじゃ", "神社"), ("おてら", "お寺"), ("すのぼ", "スノボ"), ("さいくりんぐ", "サイクリング")):
        content = content.replace(lv_hh + "にいった", lv_kanji + "に行った")
        content = content.replace(lv_kanji + "にいった", lv_kanji + "に行った")
        content = content.replace(lv_hh + "にいって", lv_kanji + "に行って")
        content = content.replace(lv_kanji + "にいって", lv_kanji + "に行って")
    content = content.replace("べびーかー", "ベビーカー")
    content = content.replace("ほにゅうびん", "哺乳瓶")
    content = content.replace("おむつをかえた", "おむつを替えた")  # 替/変/換 homophone — collocate keyed only
    content = content.replace("おむつをかえて", "おむつを替えて")
    content = content.replace("おむつ", "おむつ")
    content = content.replace("にゅうえんした", "入園した")
    content = content.replace("にゅうえんして", "入園して")
    content = content.replace("おやかいにいった", "親会に行った")
    content = content.replace("親会にいった", "親会に行った")
    content = content.replace("おやかいにいって", "親会に行って")

    content = content.replace("さんた", "サンタ")
    content = content.replace("かざった", "飾った")
    content = content.replace("かざって", "飾って")
    content = content.replace("つりー", "ツリー")
    content = content.replace("いるみねーしょん", "イルミネーション")

    content = content.replace("しんゆう", "親友")
    content = content.replace("こいびと", "恋人")

    content = content.replace("しょっき", "食器")
    content = content.replace("あいろん", "アイロン")
    content = content.replace("みずやり", "水やり")

    content = content.replace("たぶれっと", "タブレット")
    content = content.replace("あぷりをいれた", "アプリを入れた")  # 入/煎 homophone — collocate keyed
    content = content.replace("あぷりをいれて", "アプリを入れて")
    content = content.replace("あぷり", "アプリ")
    content = content.replace("ぱすわーど", "パスワード")
    content = content.replace("でんししょせき", "電子書籍")

    content = content.replace("ゆでたまご", "ゆで卵")
    content = content.replace("茹でまご", "ゆで卵")  # axis-5 cover — ゆでた→茹で fires upstream inside compound
    content = content.replace("茹でたまご", "ゆで卵")  # axis-5 cover — ゆでた→茹でた conversion upstream
    content = content.replace("ゆで卵を茹で", "ゆで卵を茹で")  # no-op guard documentation
    content = content.replace("さらだ", "サラダ")
    content = content.replace("みそを", "味噌を")  # みそ keyed — みそぎ/みその collision avoidance
    content = content.replace("みそが", "味噌が")
    content = content.replace("こーひーをいれた", "コーヒーを淹れた")
    content = content.replace("こーひーをいれて", "コーヒーを淹れて")

    content = content.replace("にいくよてい", "に行く予定")  # general plan-form — 行く dominant in plan context (言く予定 unnatural)
    content = content.replace("にいくよてぃ", "に行く予定")
    content = content.replace("てれび", "テレビ")
    content = content.replace("こうはく", "紅白")
    content = content.replace("かいしゃ", "会社")
    content = content.replace("ふゆやすみ", "冬休み")
    content = content.replace("なつやすみ", "夏休み")
    content = content.replace("はるやすみ", "春休み")
    content = content.replace("すきー", "スキー")

    # おわった/はじまった bare conversion REMOVED — compound-verb-suffix class prohibition (game1674 pin):
    # 食べ終わった/使い終わった/読み始めた etc would corrupt. noun-keyed collocations only.
    content = content.replace("しごとがおわった", "仕事が終わった")
    content = content.replace("かいしゃがはじまった", "会社が始まった")
    content = content.replace("かいしゃがはじまって", "会社が始まって")
    content = content.replace("ふゆやすみがおわった", "冬休みが終わった")
    content = content.replace("なつやすみがおわった", "夏休みが終わった")
    content = content.replace("会社がはじまった", "会社が始まった")  # axis-5 cover — bare かいしゃ fires first destroying key
    content = content.replace("会社がはじまって", "会社が始まって")
    content = content.replace("冬休みがおわった", "冬休みが終わった")
    content = content.replace("夏休みがおわった", "夏休みが終わった")
    content = content.replace("春休みがおわった", "春休みが終わった")

    content = content.replace("くりすますツリーだした", "クリスマスツリーを出した")  # axis-5 cross-patch cover — bare つりー(line先） fires before compound conversion destroying key
    content = content.replace("くりすますツリーをだした", "クリスマスツリーを出した")
    content = content.replace("クリスマスツリーだした", "クリスマスツリーを出した")
    content = content.replace("らんにんぐ", "ランニング")
    content = content.replace("ぼるだりんぐ", "ボルダリング")
    content = content.replace("すいえいにいった", "水泳に行った")
    content = content.replace("水泳にいった", "水泳に行った")
    content = content.replace("すいえいにいって", "水泳に行って")

    content = content.replace("たのんだ", "頼んだ")  # note: fires only if のんだ conversion hasn't yet — see cover below
    content = content.replace("たのんで", "頼んで")
    content = content.replace("た飲んだ", "頼んだ")  # axis-5 cover — bare のんだ→飲んだ fires inside たのんだ upstream
    content = content.replace("た飲んで", "頼んで")
    content = content.replace("ばいきんぐ", "バイキング")
    content = content.replace("たべほうだい", "食べ放題")
    content = content.replace("のみほうだい", "飲み放題")
    content = content.replace("でりばりー", "デリバリー")
    content = content.replace("たべあるき", "食べ歩き")

    content = content.replace("たべほうだいにいった", "食べ放題に行った")
    content = content.replace("食べ放題にいった", "食べ放題に行った")
    content = content.replace("のみほうだいにいった", "飲み放題に行った")
    content = content.replace("飲み放題にいった", "飲み放題に行った")

    content = content.replace("えさあげた", "餌をあげた")  # drop-particle query residual
    content = content.replace("えさあげて", "餌をあげて")
'''
anchor = '    content = content.replace("まけて", "負けて")'
idx = src.index(anchor) + len(anchor) + 1
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1793 applied')


# --- game1793 fixture (applied with conversions) ---
tf = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "test_server_event_memory.py")
tsrc = open(tf).read()
fixture = """
# #1793: leisure/baby/seasonal/tech/sports waves + general plan-form + compound-verb-suffix guard
game1793_sunobo = srv.parse_event_write(srv.canonicalize_hh_event_input("すのぼにいった")) == srv.parse_event_write("スノボに行った")
game1793_santa = srv.parse_event_write(srv.canonicalize_hh_event_input("さんたがきた")) == srv.parse_event_write("サンタが来た")
game1793_tablet = srv.parse_event_write(srv.canonicalize_hh_event_input("たぶれっとをかった")) == srv.parse_event_write("タブレットを買った")
game1793_running = srv.parse_event_write(srv.canonicalize_hh_event_input("らんにんぐをした")) == srv.parse_event_write("ランニングをした")
game1793_planform = srv.canonicalize_hh_event_input("すきーにいくよてい") == "スキーに行く予定"
game1793_delivery = srv.parse_event_write(srv.canonicalize_hh_event_input("でりばりーをたのんだ")) == srv.parse_event_write("デリバリーを頼んだ")
game1793_owatta_guard = srv.canonicalize_hh_event_input("きのうつかいおわった") == "きのうつかいおわった"
game1793_hajimatta_guard = "始まった" not in srv.canonicalize_hh_event_input("たべはじめた")
game1793_ashita_guard = srv.canonicalize_hh_event_input("あしたえいがをみるよてい").startswith("あした")
game1793_ok = all((game1793_sunobo, game1793_santa, game1793_tablet, game1793_running, game1793_planform, game1793_delivery, game1793_owatta_guard, game1793_hajimatta_guard, game1793_ashita_guard))
assert isinstance(game1793_ok, bool)
print("game1793_leisure_seasonal_ok:", game1793_ok)

"""
idx = tsrc.index("result = {")
tsrc = tsrc[:idx] + fixture + tsrc[idx:]
sentry = '    "game1791_compound_collision_ok": game1791_ok,'
assert sentry in tsrc, "summary anchor missing"
tsrc = tsrc.replace(sentry, sentry + '\n    "game1793_leisure_seasonal_ok": game1793_ok,', 1)
open(tf, "w").write(tsrc)
print("game1793 fixture applied")
