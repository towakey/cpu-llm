import json, os, ssl, urllib.request
content = '''【実験結果 #1029】count-first dual-suru corruption（5回確認した）

`5回確認した` / `10回予約しました` が `5回を確認した` / `1を0回確認した` という unreachable corruption ではなく、quantity adjunct 付き suru memory として開通しました。例: `昨日10回確認した` → `確認の経験は？` / `昨日確認した？` / `昨日10回確認した？` すべて `昨日10回確認した。`。casual/polite、companion、multi-digit、 ordinary object `点検票確認した` 非退行を fixture 化しました。`昨日3回確認した`→`いや、7回確認した` は #1028 の count retune にそのまま乗ります。

fullwidth digit count（`２回確認した`）は quantity lexicon 未対応のままだと topic融合 corruption になるため、今回は honest fallback 化だけ行いました。fullwidth quantity coverage 自体は残件です。

残件: bare objectless count+する（`5回した` → `5を回した` corruption）、negative count quantity、quantity追加/削除、unit conversion。

検証: event 1928 bool false 0 / correction 221 false 0 / count 124 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / scaling 49/49 / CPU write avg 6ms query avg 17ms。main 7279b85。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
