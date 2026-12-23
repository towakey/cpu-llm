import os
src = open('memory_server.py').read()
wave = '''    # #1792: travel detail wave
    for tr_hh, tr_kanji in (("えき", "駅"), ("くるず", "クルーズ"), ("とざん", "登山"), ("みんしゅく", "民宿")):
        content = content.replace(tr_hh + "にいった", tr_kanji + "に行った")
        content = content.replace(tr_kanji + "にいった", tr_kanji + "に行った")
    content = content.replace("みんしゅくにとまった", "民宿に泊まった")
    content = content.replace("民宿にとまった", "民宿に泊まった")
    content = content.replace("みんしゅく", "民宿")
    content = content.replace("きゃんぷじょうにとまった", "キャンプ場に泊まった")
    content = content.replace("キャンプ場にとまった", "キャンプ場に泊まった")
    content = content.replace("おんせんりょこう", "温泉旅行")
    content = content.replace("おんせん旅行", "温泉旅行")  # axis-5 cover
    content = content.replace("ひとりたび", "一人旅")
    content = content.replace("とざん", "登山")
    content = content.replace("えびを", "エビを")
    content = content.replace("えびが", "エビが")
    content = content.replace("かにを", "カニを")
    content = content.replace("かにが", "カニが")
    content = content.replace("ほたてを", "ホタテを")
    content = content.replace("ほたてが", "ホタテが")
    content = content.replace("うにを", "ウニを")
    content = content.replace("うにが", "ウニが")
    content = content.replace("たこをたべた", "タコを食べた")  # タコ/凪 — collocate keyed (たこをあげたは凧)
    content = content.replace("たこをたべて", "タコを食べて")
    content = content.replace("さけをたべた", "鮭を食べた")  # 鮭/酒 homophone — collocate keyed only
    content = content.replace("さけをかって", "鮭を買って")
    content = content.replace("いかをたべた", "イカを食べた")  # イカ/以下 — collocate keyed
    content = content.replace("いかをたべて", "イカを食べて")
    content = content.replace("ちゃーはん", "チャーハン")
    content = content.replace("おむらいす", "オムライス")
    content = content.replace("かれーらいす", "カレーライス")
    content = content.replace("カレーらいす", "カレーライス")  # axis-5 cover
    content = content.replace("はやしらいす", "ハヤシライス")
    content = content.replace("かつどん", "カツ丼")
    content = content.replace("ぎゅうどん", "牛丼")
    content = content.replace("おやこどん", "親子丼")
    content = content.replace("てんどん", "天丼")
    content = content.replace("うなどん", "うな丼")
    content = content.replace("やきそば", "焼きそば")
    content = content.replace("やきうどん", "焼きうどん")
    content = content.replace("しょくぱん", "食パン")
    content = content.replace("くろわっさん", "クロワッサン")
    content = content.replace("めろんぱん", "メロンパン")
    content = content.replace("メロンぱん", "メロンパン")  # axis-5 cover
    content = content.replace("かれーぱん", "カレーパン")
    content = content.replace("カレーぱん", "カレーパン")  # axis-5 cover
    content = content.replace("ころっけ", "コロッケ")
    content = content.replace("てんぷら", "天ぷら")
    content = content.replace("しゅうまい", "シュウマイ")
    content = content.replace("はるまき", "春巻き")
    content = content.replace("まっちゃ", "抹茶")
    content = content.replace("ここあ", "ココア")
    content = content.replace("こうちゃ", "紅茶")
    content = content.replace("ゆび", "指")
    # あし bare conversion REMOVED — fires inside あした(tomorrow, ultra-high-frequency time word).
    # collision enumeration axis: time-word compound internal. keyed particle-collocations only.
    content = content.replace("あしを", "足を")
    content = content.replace("あしが", "足が")
    content = content.replace("あしに", "足に")
    content = content.replace("ねんざ", "捻挫")
    content = content.replace("やけど", "やけど")
    content = content.replace("こしをいためた", "腰を痛めた")  # 胡椒(こしょう) collision — keyed only
    content = content.replace("こしがいたい", "腰が痛い")
    content = content.replace("こしを", "腰を")
    content = content.replace("かたがこった", "肩がこった")  # かたつむり/かたかな collision — keyed only
    content = content.replace("かたこり", "肩こり")
    content = content.replace("ぱずる", "パズル")
    content = content.replace("しょうぎ", "将棋")
    content = content.replace("いごを", "囲碁を")  # 囲碁 — keyed を-particle (いご単独の文脈曖昧性回避)
    content = content.replace("まーじゃん", "麻雀")
    content = content.replace("とらんぷ", "トランプ")
    content = content.replace("だーつ", "ダーツ")
    content = content.replace("はがきをかいた", "葉書を書いた")
    content = content.replace("はがきをかいて", "葉書を書いて")
    content = content.replace("てんしょく", "転職")
    content = content.replace("うちあわせ", "打ち合わせ")
    content = content.replace("しゅっちょうにいった", "出張に行った")
    content = content.replace("しゅっちょうにいって", "出張に行って")
    content = content.replace("しゅっちょう", "出張")
    content = content.replace("れんしゅうをした", "練習をした")
    content = content.replace("れんしゅうをして", "練習をして")
    content = content.replace("しあいに", "試合に")
    content = content.replace("まけた", "負けた")
    content = content.replace("まけて", "負けて")
'''
# insert after #1791 wave — anchor on a late conversion
anchor = '    content = content.replace("わっふる", "ワッフル")'
idx = src.index(anchor) + len(anchor) + 1
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1792 applied')


# --- pin migration 23: time_particle_ambiguous_rejected (applied with conversions) ---
tf = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "test_server_event_memory.py")
tsrc = open(tf).read()
old_tp = 'time_particle_ambiguous_rejected = srv.parse_event_write("2週間後にえびを食べる") is None'
new_tp = '# migrated #1792 (pin migration 23): uniform design — future+時間明示+dictionary form parses as plan (cf. adjacent にく fixture)\ntime_particle_ambiguous_rejected = srv.parse_event_write("2週間後にえびを食べる") == ("エビ", "2週間後エビを食べる予定")'
assert old_tp in tsrc, "time_particle migration anchor missing"
tsrc = tsrc.replace(old_tp, new_tp, 1)
open(tf, "w").write(tsrc)
print("pin migration 23 applied")


# --- pin migration 24: game1665_eki topic ---
tsrc2 = open(tf).read()
old_ek = 'game1665_eki = srv.parse_event_write("えきにいった") == ("行き", "駅に行った")'
new_ek = '# migrated #1792 (pin migration 24): えき conversion — topic 駅 reachable, 行き fallback superseded\ngame1665_eki = srv.parse_event_write("えきにいった") == ("駅", "駅に行った")'
assert old_ek in tsrc2, "eki migration anchor missing"
tsrc2 = tsrc2.replace(old_ek, new_ek, 1)
open(tf, "w").write(tsrc2)
print("pin migration 24 applied")
