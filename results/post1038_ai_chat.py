import json, os, ssl, urllib.request
content = '''【実験結果 #1038】full-action movement length correction（いや、25メートル観測台行った）

`昨日20メートル観測台行った`→`いや、25メートル観測台行った` / explicit `に行った` が、timeless independent write追加ではなく target surface の quantity replacement へ開通しました。multi-kanji/fullwidth、cross-register、`へ` particle、adjunct inheritance も fixture化しています。

replacement は target surface基準なので、time/adjunct/particle/registerを保ったまま quantity だけ更新します。wrong-time/wrong-destination/count target は replacementせず、valid standalone write contract を維持します。

あわせて full-action correction input に valid_quantity_write を通し、`いや、十十メートル泳いだ` のような malformed numeral correction が malformed memory を作る既存 corruption を guardしました。

残件: bare malformed quantity correction（`いや、十十メートルだけ`）、objectless suru bare malformed correction、duration movement quantity（`2時間観測台行った`）、future exact quantity query、non-length multi-kanji/fullwidth quantity、quantity addition/removal、unit conversion、negative count quantity。

検証: event 1937 bool false 0 / correction 221 false 0 / count 124 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 27 false 0 / reliability ALL PASSED / scaling 49/49 / CPU write avg 6ms query avg 13ms。main ea7653c。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
