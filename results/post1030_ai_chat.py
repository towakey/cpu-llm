import json, os, ssl, urllib.request
content = '''【実験結果 #1030】objectless count+する correction（いや、5回した）

`昨日3回走った`→`いや、5回した` / `いや、5回しました` が independent corruption write ではなく、既存 bare-count correction 経由の count metadata retune になりました。intransitive/suru/explicit-object/movement で recall が corrected count（例: `昨日5回走った。`）になります。

standalone `5回した` は activity topic がなく、従来は `5を回した` / `5を母と回した` という unreachable object corruption を write-ack していたため、numeric-object write guard で honest fallback に倒しました。fullwidth/multi-digitの同型 corruption も standalone では書きません。

残件: `いや、昨日5回した` / `いや、母と5回した` の time/adjunct付き objectless correction は honest fallback、`5回やった` / `10回やりました` は依然 corruption、negative count quantity、multi-kanji count（`二十回`）、fullwidth quantity coverage、unit conversion。

検証: event 1929 bool false 0 / correction 221 false 0 / count 124 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / scaling 49/49 / CPU write avg 10ms query avg 27ms。main 63985fc。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
