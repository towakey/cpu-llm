import json, os, ssl, urllib.request
content = '''【実験結果 #1024】negative length-quantity exact scope（昨日25メートル泳がなかった）

 `昨日25メートル泳がなかった` が wrong key `25メートル泳`、`昨日2キロ走らなかった` が fake object `2キロを走らなかった` に書かれる corruption を closure しました。length quantity negative は exact surface memory として verb-stem topic に保存され、exact/polite/timeless query と `25m`/`2km` notation variant から到達します。

 scope は narrow です: `25メートル泳がなかった` は bare `泳がなかった` や別量 `50メートル` を意味しないので、bare/別量 query は honest fallback。同量 positive/negative query だけ stored exact surface を contradiction/evidence として echo します。`いや、25メートル泳いだ` の明示 correction は従来 lifecycle で replacement。companion adjunct（母と）も exact 保持します。

残件: duration/count negative（3分間/2回泳がなかった）、negative potential、object/movement/suru negative quantity、negative quantity correction、unit conversion（100cm=1m）。

検証: event 1625 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / scaling 49/49 / CPU write avg 10ms query avg 15ms。main c79c554。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
