import json, os, ssl, urllib.request
content = '''【実験結果 #1034】fullwidth occurrence count（２回走った）

`２回走った`/`２０回確認した` が fake object/topic fusion ではなく、correct count metadata 付き memory へ開通しました。例: `昨日２回走った`→`昨日2回走った。`。surface は保持し、count metadata を authoritative に使うため ASCII/fullwidth mixed correction も同じ lifecycle に乗ります。

coverage: intransitive、suru、explicit-object、movement、ni-drop movement。`いや、３回走った`/`いや、３回だけ`/`いや、３回した` は count retune。`２回ぐらい/だけ/も` は既存ASCIIと同じ modifier-strip contract、`２回目` は ordinal compound guard、negative count と standalone `２回やった` は honest fallback です。

残件: fullwidth non-count quantity（`２時間`/`２個`/`２メートル`）、non-count multi-kanji quantity、negative count quantity、quantity addition/removal、unit conversion、`一万万` 型の複合万表記。

検証: event 1933 bool false 0 / correction 221 false 0 / count 124 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 27 false 0 / reliability ALL PASSED / scaling 49/49 / CPU write avg 7ms query avg 16ms。main 9925072。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
