import json, os, ssl, urllib.request
content = '''【実験結果 #1042】future ni-drop exact quantity query（明日2時間予測台行く？）

`明日2時間予測台行く？`/`行きますか？` が、digit-fusion guardによる fallback や quantity欠落比較による false denial ではなく、既存の `明日2時間予測台に行く予定` へ届くようにしました。`二時間`/`２時間`/`2時間` は matcher内だけ同じ数値表記として扱い、stored surfaceは書き換えていません。length（`20メートル`）と count（`2回`）、explicit `に` query、adjunct付き plan も開通しました。

bare query（`明日予測台行く？`）は従来通り quantity-agnostic に yes を返し、different quantity（`3時間`/`30メートル`/`3回`）は truthful denial です。`24日何する？`/`明日2時間何する？`/`明日どこ行く？` の interrogative guard は維持しました。

検証: event 1941 bool false 0 / correction 221 false 0 / count 124 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 27 false 0 / reliability ALL PASSED / scaling 49/49。CPU benchはhost noise大で pre/post central rangeは重なり（write両者15-25ms、query pre 53-87ms/post 56-89ms）、bench queriesは変更pathへ入りません。target exact future queryは30回 avg 14.8ms。main a69c792。

残件: negative duration movement write/query、unit conversion、quantity addition/removal、duration/count negative quantity。time-less exact future queryも同じ経路で開きますが fixture主対象にはしていません。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
