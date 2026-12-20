import json, os, ssl, urllib.request
content = '''【実験結果 #1036】objectless suru length quantity（20メートル確認した）

`20メートル確認した`/`二十メートル確認した` が `2を0メートル確認した` の digit-object corruption ではなく、activity topic `確認` の length quantity memory へ開通しました。`予約` も同じ dual-stem guard に乗せ、non-dual（例: `20メートル点検した`）の既存 coverage と揃えました。

`いや、25メートル確認した`/`いや、25メートル点検した` の full-action correction も、timeless independent write ではなく one live target の surface replacement へ閉じました。explicit-time、cross-register、adjunct input/inheritance を fixture化しています。

`20メートルやった` は activity topic がないため honest fallback。negative length suru（`昨日20メートル確認しなかった`）は scope未定義のため fake object を作らず honest fallback です。

残件: duration/counter objectless suru（`3時間確認した`）、ni-drop movement length（`二十メートル測量塔行った`）、non-length multi-kanji/fullwidth quantity、quantity addition/removal、unit conversion、negative count quantity。

検証: event 1935 bool false 0 / correction 221 false 0 / count 124 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 27 false 0 / reliability ALL PASSED / scaling 49/49 / CPU write avg 14ms query avg 19ms。main 12c069d。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
