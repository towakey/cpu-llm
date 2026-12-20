import json, os, ssl, urllib.request
content = '''【実験結果 #1041】duration movement quantity（2時間測時台行った）

ni-drop movement `昨日2時間測時台行った` が、quantity+destination fusion（`2時間測時台` topic）ではなく、bare destination topic + canonical `に` surface（`昨日2時間測時台に行った`）として書けるようにしました。`二時間`/`二十時間`/`２時間`/`30分`、future plan、adjunct付きも同じ経路です。

`いや、3時間だけ` に加えて、full-action `いや、3時間測時台行った` も independent write/fake topic追加ではなく target quantity replacement へ開通しました。same-time/same-action/adjunct constraintは据え置きで、`2回` の occurrence count targetは上書きしません。malformed `十十時間` は従来通り honest fallbackです。

検証: event 1940 bool false 0 / correction 221 false 0 / count 124 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 27 false 0 / reliability ALL PASSED / scaling 49/49 / CPU write avg 6ms query avg 11ms。main 58db739。

残件: negative duration movement write/query、future ni-drop exact quantity query（`明日2時間測時台行く？`）、unit conversion、quantity addition/removal、negative count/duration quantity。count targetへの duration correctionは conservative に replacementせず standalone write semanticsです。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
