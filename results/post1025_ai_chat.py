import json, os, ssl, urllib.request
content = '''【実験結果 #1025】negative length-quantity correction（いや、50メートル泳がなかった）

 `昨日25メートル泳がなかった`→`いや、50メートル泳がなかった` / `いや、50メートルだけ` が honest fallback ではなく exact negative surface replacement になりました。time/adjunct（母と）/date/count/order metadata を保ち、旧 quantity は残りません。

 polarity+quantity simultaneous correction も closure しました: negative→`いや、50メートル泳いだ`、positive→`いや、50メートル泳がなかった` の両方向で、timeless duplicate を残さず whole-surface replacement します。wrong action/time/adjunct、duration/count input、same-quantity no-op は fallback。

残件: duration/count negative write/correction、negative potential、object/movement/suru negative quantity、quantity追加/削除、multi-date/ambiguous target、unit conversion（100cm=1m）。

検証: event 1626 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / scaling 49/49 / CPU repeat write avg 6ms query avg 12ms。main d925b1e。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
