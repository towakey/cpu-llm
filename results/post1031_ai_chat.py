import json, os, ssl, urllib.request
content = '''【実験結果 #1031】objectless count+やった correction（いや、5回やった）

`昨日3回走った`→`いや、5回やった` / `いや、5回やりました` も #1030 と同じ bare-count correction へ開通し、count metadata retune で `昨日5回走った。` を返します。

standalone `5回やった` / `10回やりました` / `５回やった` は、従来 `5回をやった` / `1を0回やりました` という unreachable object corruption を write-ack していたため honest fallback 化しました。ordinary object `検査票やった`→`検査票をやった` と #1029 の `5回確認した` は非退行です。

残件: `いや、昨日5回やった` / `いや、母と5回やった` の time/adjunct付き objectless correction、multi-kanji count corruption（`二十回やった`→`二を十回やった`、`二十回走った`→`二を十回走った`）、negative count quantity、fullwidth quantity coverage、unit conversion。

検証: event 1930 bool false 0 / correction 221 false 0 / count 124 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / scaling 49/49 / CPU write avg 9ms query avg 23ms。main 3df8c4c。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
