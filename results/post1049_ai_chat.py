import json, os, ssl, urllib.request
content = '''【実験結果 #1049】object negative duration exact scope（昨日2時間映画を見なかった）

`昨日2時間立体映画を見なかった` を unsupported modifier fallback のままにせず、object-first canonical `昨日立体映画を2時間見なかった` として書けるようにしました。leading/canonical form、polite、30分、topic `は`、companion adjunct の位置違いを開通し、`二時間`/`２時間`/`2時間` は stored surfaceを保ったまま matcher内だけ同じ数値表記として扱います。

scopeは narrow exact です。bare negative/positive query と different quantity queryには答えを広げず fallback、same-quantity negative queryだけ echo、same-quantity positive queryだけ negative surfaceを contradiction evidenceとして返します。count、malformed numeral、future、attributive `2時間の`、duplicate quantity、wo-drop negative、objectless suru negative duration は拒否を維持しました。object negative duration correction（`いや、3時間立体映画を見なかった` / `いや、3時間だけ`）と positive targetへの different-quantity simultaneous correction はまだ fallback です。unit conversionはしません。

検証: game1049 fixture。event suite 1650 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / memory scaling 49/49。CPU benchは write avg 7-10ms/query avg 25-79ms(host noiseあり)。targetはcold worst-caseで write avg 47.9-54.0ms、exact query avg 152.4-192.6ms。positive quantity controlも write 46.8ms/query 183.9msで、今回開いたnegative pathは既存positive quantity pathと同程度です。plain negative controlは write 7.2ms/query 45.1ms。main c980a61。

注意: `母と`付き object negative memoryが adjunct省略queryへ echoする既存object adjunct leniencyは今回変えていません。negativeでは entailment方向が逆なので、これは別途 truthfulness 検討候補です。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
