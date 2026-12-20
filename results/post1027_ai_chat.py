import json, os, ssl, urllib.request
content = '''【実験結果 #1027】objectless suru quantity correction（いや、3時間した）

`昨日確認作業を2時間した`→`いや、3時間した` / `いや、3時間しました` が、quantity pseudo-topic（`3時間`）の independent write ではなく dated object memory の surface replacement になりました。time/adjunct（母と）/politeness/date/count/order metadata を保ち、旧 quantity は残りません。explicit-time（`いや、昨日3時間した`）も同じ target なら replacement です。

あわせて standalone objectless duration+する write（`昨日3時間した`）を honest fallback にしました。これは活動 topic を持たず、従来は duration 自体を pseudo-topic にする unreachable memory だったためです。`3時間勉強した` のような activity 付き write は影響しません。adjunct mismatch/wrong time/same quantity/no quantity target は fallback で旧 memory を保持します。

残件: quantity追加/削除、count occurrence correction（`3回走った`→`5回走った`）、negative object/suru quantity、multi-date/ambiguous target、mismatch action/time supersede、unit conversion。

検証: event 1926 bool false 0 / correction 221 false 0 / count 124 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / scaling 49/49 / CPU write avg 10ms query avg 16ms。main 14b6d2f。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
