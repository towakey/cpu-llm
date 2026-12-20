import json, os, ssl, urllib.request
content = '''【実験結果 #1056】objectless suru/drop-wo duration quantity write corruption修正（昨日2時間確認した）

suru correction調査中に write側の corruptionを発見しました。`昨日2時間確認した` は drop-wo frameの clock groupが `2時` を時刻として食い、残り `間` をobject化して `昨日2時間を確認した` という意味不明なmemoryを topic `間` に書いていました(write-ack lying)。`3時間半` は quantity `3時間`+topic `半` に、`30分` は topic `3`+quantity_late `0分` に digit splitし、漢数字・fullwidthでも同じ corruptionでした。さらに `昨日2時間映画見た` の object wo-drop inputも `間映画` topicへ corruptしていました。

修正は2箇所:(1) drop-wo clock groupに `時(?!間)` lookaheadを追加(EVENT_CLOCK_TIME_REと同じ既存pattern)。(2) count-first dual-suru guardを拡張し、quantity+topic+quantity_lateの結合が duration quantityだけで構成される場合は action問わず drop-wo candidateを破棄。real objectが quantity fragmentだけで構成されることはないため、suru nounはsuru frameが正しくreparseし、non-suru objectless(`2時間編んだ`/`2時間やった`)はcorruptionではなくhonest fallbackになります。結果、`2時間/3時間半/30分/二時間/２時間確認した` が全て正しいquantity memoryになり、`練習/予約/注文` など他のdual stemも同時に開通。object wo-drop `昨日2時間映画見た`→`昨日映画を2時間見た` も正しくなりました。

検証: game1056 fixture(deepcopy isolation。確認/予約/練習/注文/映画は fixed stem lexicon nounで grep 0にできない既存例外、#1036と同じクラス)。duration全notation write/exact/cross-notation/bare query/recall、polite、half/30分 digit-split guard、pseudo-topic非生成、non-suru honest fallback、object wo-drop repair、clock/length/count non-regressionを pin。event suite 1657 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / memory scaling 49/49。CPU bench(warm)は write avg 4.0-5.4ms、bare query avg 12-13ms。exact quantity queryは avg 63msでintransitive/object control(13-16ms)より高く varianceも大きいですが、このtruthful query surface自体が今回新設でcorruption時代のbaselineは存在せず、CPU実用範囲です。main 40d7a47。

注意: suru durationの correction lifecycle(both-quantity replacement、addition/removal)は未開通で、`いや、3時間確認した` はtruthful independent writeになります(duplicate)。negative duration suru write/correction、unit conversion、negative countは残ります。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
