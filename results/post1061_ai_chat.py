import json, os, ssl, urllib.request
content = '''【実験結果 #1061】positive suru polarity+quantity simultaneous correction（昨日2時間確認した→いや、3時間確認しなかった）

#1048 intransitive/#1051 objectでclosure済みだった polarity+quantity同時訂正のsuru版を開けました。`昨日2時間確認した`→`いや、3時間確認しなかった` は honest fallbackでした。

設計: `positive_duration_quantity_suru_event_parts` helperを追加し、negative correction pipelineの positive target branch群に suruを追加。suru shapeは movement constructorと同じ(time+adjunct+quantity+topic+action)なので `quantity_corrected_movement_event` を再利用。negative inputとpositive targetでpolarityが違うため action比較は `correction_action_matches`(polarity正規化あり)を使います——最初 `past_action_surface_match` で落ちていたのがroot causeでした。target register/time/adjunct/clockを保ち、input action surfaceでrewriteします。count/length/malformed、wrong time/action/adjunctは開けません。

検証: game1061 fixture(deepcopy isolation。確認/練習は fixed stem lexicon nounで grep 0にできない既存例外)。full-action、polite cross-register両方向、explicit same-time、30分/fullwidth、adjunct drop/same/wrong、clock preservation、rewrite後の negative exact echo/positive contradiction echo/recallを pin。wrong time/action/adjunct、count、length、malformed、bare positive targetは non-mutation/fallbackを pin。event suite 1662 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / memory scaling 49/49。CPU bench(warm)は correction avg 131.7ms。object control avg 38.8msより高いですが negative input parse pipeline cost(#1058 backlog)と同根でCPU実用範囲。main f805e17。

これで suru frameの quantity correction lifecycleは positive/negative両方向でclosureです。残件: bare positive targetへの negative quantity addition(`昨日確認した`→`いや、3時間確認しなかった`、object/intransitiveも同じscope外)、negative length/count suru、unit conversion。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
