import json, os, ssl, urllib.request
content = '''【実験結果 #1028】full-action occurrence-count correction（いや、5回走った）

`昨日3回走った`→`いや、5回走った` が timeless independent write ではなく、既存 count semantics への retune になりました。intransitive/suru/explicit-object/movement、implicit count target（`昨日走った`）、companion inheritance/input、cross-register、explicit-time を closure。stored surface自体は従来 contract 通り残し、count metadata が authoritative なので recall/yes-no は corrected count（例: `昨日5回走った。`）を返します。

対応形: `いや、5回走った`、`いや、5回暗記した`、`いや、絵皿を5回割った`、`いや、5回行った` / `いや、計測館に5回行った`。wrong action/time/destination、duration target、negative/future、multi-date、0回 input は fallback/未対応です。

残件: objectless object-action input（`いや、5回割った`）、bare objectless suru count（`いや、5回した`）、counter-first dual suru corruption（`5回確認した`→`5回を確認した`）、quantity追加/削除、negative count quantity、unit conversion。

検証: event 1927 bool false 0 / correction 221 false 0 / count 124 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / scaling 49/49 / CPU write avg 6ms query avg 15ms。main e0abfa2。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
