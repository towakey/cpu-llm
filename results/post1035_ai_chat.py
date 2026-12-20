import json, os, ssl, urllib.request
content = '''【実験結果 #1035】multi-kanji/fullwidth length quantity（二十メートル泳いだ）

`二十メートル泳いだ`/`２０メートル泳いだ` が digit split/fake object ではなく、correct length quantity memory へ開通しました。surface は保持しつつ scope key では `20メートル`/`二十メートル`/`２０メートル` を同じ 20m として扱うため、表記違いの exact query も到達します。

coverage: intransitive、explicit-object、explicit-particle movement、negative exact scope、positive/negative quantity correction、polarity inverse correction。`いや、二十五メートル泳いだ`/`いや、二十五メートルだけ` は surface replacement、`昨日二十メートル泳がなかった`→`いや、二十五メートル泳がなかった` も replacement です。`十十メートル` は positive/negative/future とも honest fallback。`20キログラム` の既存 weight quantity を length `20キロ` へ partial split しない ordering guard も入れました。

残件: non-length multi-kanji/fullwidth quantity（`二十時間`/`二十個`/`２時間`/`２個`）、objectless suru length（`二十メートル確認した`）、ni-drop movement length（`二十メートル測量塔行った`）、unit conversion、quantity addition/removal、negative count quantity。

検証: event 1934 bool false 0 / correction 221 false 0 / count 124 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 27 false 0 / reliability ALL PASSED / scaling 49/49 / CPU write avg 7ms query avg 12ms。main 48c4971。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
