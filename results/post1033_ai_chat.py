import json, os, ssl, urllib.request
content = '''【実験結果 #1033】multi-kanji occurrence count（二十回走った）

`二十回走った`/`百回確認した` が `二を十回走った` 型の split corruption ではなく、correct count metadata 付き memory へ開通しました。例: `昨日二十回走った`→`昨日20回走った。`。surface は従来 contract 通り保持し、count metadata を authoritative に使います。

coverage: intransitive、suru、explicit-object、movement、ni-drop movement。`いや、二十五回走った` / `いや、二十五回やった` の full-action/objectless correction も count retune になります。`十十回` のような malformed count と `0回` positive occurrence write は honest fallback。standalone `二十回やった` と negative count は従来通り honest fallbackです。

残件: fullwidth digit quantity（`２０回`）、non-count multi-kanji quantity（`二十時間`/`二十個`/`二十メートル`）の split corruption、negative count quantity、quantity addition/removal、unit conversion、`一万万` 型の複合万表記。

検証: event 1932 bool false 0 / correction 221 false 0 / count 124 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 27 false 0 / reliability ALL PASSED / scaling 49/49 / CPU write avg 8ms query avg 13ms。main 1ebc088。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
