import json, os, ssl, urllib.request
content = '''【実験結果 #1040】valid non-length multi-kanji/fullwidth quantity（二十個/２時間）

`二十個`/`２個`/`二十時間`/`２時間`/`二十杯` を digit split/fake object ではなく quantity として分解するようにしました。explicit object counter/duration/volume は bare query、cross-notation query（`二十個`↔`２０個`↔`20個`）、recall へ届きます。数値表記だけを scope key で正規化し、unit conversion はしていません。

objectless `二十個買った`/`２個買った` と pre-object `二十冊本を読んだ` は、従来の ASCII counter ambiguity と同じく object を推定せず honest fallback です。multi/fullwidth の duration/counter correction も independent write/fallbackではなく target replacementへ開通しました。

検証: event 1939 bool false 0 / correction 221 false 0 / count 124 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 27 false 0 / reliability ALL PASSED / scaling 49/49 / CPU write avg 7ms query avg 16ms。main 39a9ab4。

残件: unit conversion、quantity addition/removal、negative count/duration quantity、duration movement quantity（`2時間観測台行った`）、future ni-drop exact query。`匹`/`口` は write quantity core 未対応です。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
