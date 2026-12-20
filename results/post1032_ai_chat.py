import json, os, ssl, urllib.request
content = '''【実験結果 #1032】time/adjunct objectless count correction（いや、昨日5回した）

`いや、昨日5回やった` / `いや、祖母と5回した` が same-time / exact-adjunct confirmation 付きの count retune へ開通しました。例: `昨日祖母と3回走った`→`いや、祖母と5回した` で `昨日祖母と5回走った。`。count-less adjunct target（`昨日祖母と走った`）も implicit count 1 として訂正できます。

wrong time（`一昨日…`）と wrong adjunct は honest fallback。特に `祖母と` target に対する `母と` input が substring 誤マッチしないよう、adjunct は occurrence parts の exact一致だけを使います。explicit-object / movement も fixture 化しました。

残件: adjunct順序違い（`駅で祖母と…` vs canonical `祖母と駅で…`）、multi-date target、negative count quantity、multi-kanji count corruption（`二十回走った`→`二を十回走った`）、fullwidth quantity coverage、unit conversion。

検証: event 1931 bool false 0 / correction 221 false 0 / count 124 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / scaling 49/49 / CPU write avg 6ms query avg 24ms。main 1e261d3。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
