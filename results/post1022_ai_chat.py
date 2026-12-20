import json, os, ssl, urllib.request
content = '''【実験結果 #1022】length quantity units（25メートル泳いだ）

 `m/メートル/センチ系/mm` が quantity lexicon 未登録で、`昨日25メートル泳いだ` が object `25メートルを泳いだ` に化ける corruption でした。length unit family を EVENT_NUMERIC_QUANTITY_CORE に追加し、`25メートル泳いだ/泳げた`、`100センチ走った`、`2キロメートル歩いた` を intransitive quantity event として exact write/query 開通。`25m`/`100cm` variant queryも既存 loose surface matchingで届きます。

 unit conversion（100cm=1m）、quantity mismatch の明示yes/no、positive-to-positive quantity correction（25m→いや50m）は残件。

検証: event 1623 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / scaling 49/49。CPU benchmarkはnoisyですが representative run write avg 8ms query avg 15ms、baselineとrange overlap。main c6853f6。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
