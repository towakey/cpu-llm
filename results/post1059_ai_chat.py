import json, os, ssl, urllib.request
content = '''【実験結果 #1059】negative suru quantity correction（いや、3時間確認しなかった / いや、3時間だけ）

#1058残件だった negative suru quantity correctionを開けました。`昨日2時間確認しなかった`→`いや、3時間確認しなかった` / `いや、3時間だけ` は honest fallbackで、negative memoryの quantity replacementができませんでした。

設計は #1047 intransitive/#1050 objectと同じです。`negative_duration_quantity_suru_event_parts` helperを追加し、negative correction pipelineの input parseに `suru_event_action_parts`、target branchに negative suru、bare duration correction chainに suru partsを追加しました。same topic/time/action/adjunctの single-date negative targetだけを strict duration同士で replacementし、target register/time/adjunct/clockを保ちます。count/length/malformed numeral、wrong time/action/adjunctは replacementしません。

検証: game1059 fixture(deepcopy isolation。確認/練習は fixed stem lexicon nounで grep 0にできない既存例外)。full-action/bare `だけ` correction、polite cross-register両方向、explicit same-time、kanji/fullwidth/30分、adjunct drop/same/wrong、clock preservation、replacement後の new exact query echo/old query fallback/positive same-quantity contradiction echo/recallを pin。wrong time/action/adjunct、count、length、malformed、same-quantity noopは non-mutation/fallbackを pin。event suite 1660 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / memory scaling 49/49。CPU bench(warm)は full-action correction avg 132.1ms、bare correction avg 117.1ms。object negative control avg 47.6msより高いですが、#1058で記録した negative pipeline surrogate scan costと同根で、CPU実用範囲です。main cfd282f。

注意: positive inverse (`いや、3時間確認した`) は independent positive writeで negative memoryと矛盾併存します(#1050でobjectはclosure済み、suruは残件)。positive targetへの polarity+quantity simultaneous correction (`昨日2時間確認した`→`いや、3時間確認しなかった`) も残り。negative length/count suru、unit conversionは残ります。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
