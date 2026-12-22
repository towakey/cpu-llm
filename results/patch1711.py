src = open('memory_server.py').read()
anchor = '    content = content.replace("かいものにいくよてい", "買い物に行く予定")'
assert src.count(anchor) == 1
addition = anchor + '''
    # #1711: volunteer あした-collision + watch-purpose movement + noriokureta closures.
    # `ぼらんてぃあした` contains the time word あした as a substring — time extraction
    # rips it out producing garbage (write-ack lying). keyed conversion in the pre-pass
    # fires BEFORE time extraction. all keys unique, no negative/compound collisions
    content = content.replace("ぼらんてぃあした", "ボランティアした")
    content = content.replace("ぼらんてぃあをした", "ボランティアをした")
    # watch-purpose movement: bare `えいがみにいった` junked to topic 行き (write-ack lying)
    for watch_hh, watch_kanji in (("えいが", "映画"), ("やきゅう", "野球"), ("しあい", "試合"), ("はなび", "花火"), ("ばすけ", "バスケ"), ("さっかー", "サッカー"), ("らいぶ", "ライブ"), ("こんさーと", "コンサート"), ("すもう", "相撲")):
        content = content.replace(watch_hh + "みにいった", watch_kanji + "を見に行った")
        content = content.replace(watch_hh + "をみにいった", watch_kanji + "を見に行った")
    # key on post-conversion state: おくれた→遅れた fires upstream (line 5944),
    # so the hh key never matches — same lesson as 初詣いった (#1685)
    content = content.replace("でんしゃにのり遅れた", "電車に乗り遅れた")
    content = content.replace("でんしゃのり遅れた", "電車に乗り遅れた")'''
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1711 applied')
