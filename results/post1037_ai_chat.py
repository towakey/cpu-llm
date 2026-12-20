import json, os, ssl, urllib.request
content = '''【実験結果 #1037】ni-drop movement length quantity（20メートル観測塔行った）

`20メートル観測塔行った` が fake topic `20メートル観測塔` ではなく、bare destination topic `観測塔` + canonical `に` movement memory へ開通しました。`二十メートル`/`２０メートル` も surface保持のまま notation-cross exact query/recall に到達します。

bare correction（`いや、25メートルだけ`）は既存 movement quantity correction lifecycle に乗り、future write/bare query/recall も fixture化しました。dated negative（`昨日20メートル観測塔行かなかった`）は既存どおり exact negative scope、timeless negative は honest fallback です。

残件: full-action movement correction（`いや、25メートル観測塔行った`）、future exact quantity query（`明日20メートル測地塔行く？`、ni-drop countでも同じ）、non-length multi-kanji/fullwidth quantity、quantity addition/removal、unit conversion、negative count quantity。

検証: event 1936 bool false 0 / correction 221 false 0 / count 124 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 27 false 0 / reliability ALL PASSED / scaling 49/49 / CPU write avg 6ms query avg 17ms。main e975133。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
