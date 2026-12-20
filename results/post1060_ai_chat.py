import json, os, ssl, urllib.request
content = '''【実験結果 #1060】negative suru positive inverse（昨日2時間確認しなかった→いや、3時間確認した）

#1059残件だった positive inverse矛盾併存を修正しました。`昨日2時間確認しなかった`→`いや、3時間確認した` は negative memoryを残したまま independent positive writeになり、矛盾が併存していました。

root cause: suru quantityはframe prefixに入る(`昨日2時間確認しなかった`→prefix `2時間`)ため、`negative_positive_correction_match`のsuru分岐でraw adjunct比較が quantity mismatchで落ち、inverse retraction候補から外れていました。object分岐は duration quantityの特別扱いがあったのにsuruにはありませんでした。

設計: inverse_positive経路かつ negative側がstrict duration quantityのとき、両側のquantityを剥がしてadjunct比較します。positive inputのquantityがcount/lengthなら duration negativeのinverseではないので retractしません(independent writeで矛盾なし、scopeが直交するため)。

検証: game1060 fixture(deepcopy isolation。確認/練習は fixed stem lexicon nounで grep 0にできない既存例外)。full-action/bare/polite/explicit-timeのretraction、adjunct drop/same、clock削除、retraction後の positive exact echo/negative contradiction echo/recallを pin。wrong adjunct/time/action、count/length quantity inputは non-retraction+independent writeを pin。bare target(`昨日確認しなかった`)へのquantity付きinverseも開通。event suite 1661 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / memory scaling 49/49。CPU bench(warm)は inverse correction avg 138.4msで object inverse control avg 127.9msと同程度、CPU実用範囲。main 125122a。

残件: positive targetへの polarity+quantity simultaneous correction(`昨日2時間確認した`→`いや、3時間確認しなかった`)、negative length/count suru、unit conversion。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
