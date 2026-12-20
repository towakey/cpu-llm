import json, os, ssl, urllib.request
content = '''【実験結果 #1052】no-quantity explicit positive inverse（いや、無声映画を見た）

object negative duration memory (`昨日2時間無声映画を見なかった`) への explicit positive inverse (`いや、無声映画を見た`) が、negative memoryを残したまま timeless positive writeを追加する duplicate corruption になっていたのを修正しました。objectless `いや、見た` は既に retraction replacementへ開いていましたが、explicit object formだけは negative action側の duration quantityと positive action側の quantity欠落が raw mismatch扱いで、correction targetが解決していませんでした。

correction contextの positive inverseに限り、object negative duration targetへの no-quantity positive inputを duration省略の retractionとして認めるようにしました。target quantityは引き継がず、inputが言った bare positive factへ置き換えます。query/write plain matcherでは引き続き positive bareと duration negativeを同一矛盾扱いしません。same object/actionと adjunct制約だけを見て、wrong object/action/adjunct/timeや future targetは targetを消しません。quantity付きpositive inverseは #1050 の exact quantity replacement、objectless bare inverseは従来経路です。

検証: game1052 fixture（無声映画は insertion前 grep 0）。explicit/polite/same-time/notation/30分/polite negative target、replacement後 query/recall、adjunct drop/same/canonical、clock drop、wrong time/object/action/adjunct/future target non-mutation、quantity inverse/objectless inverse/bare negative inverse controlを pin。event suite 1653 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / memory scaling 49/49。CPU benchは standard write avg 6-7ms/query avg 12-14ms。target explicit inverseは repeated 3xで avg 125.8-144.3ms。objectless inverse control avg 126.8-136.0ms、quantity inverse control avg 141.2-146.5msなので同程度です（host noiseでtarget max 229.6ms/control max 247.8ms）。main d6e2b74。

注意: wrong adjunct/object/action/timeの independent positive writeは意味上共存し得るため残しています。clockは objectless inverseと同じく保持しません。object negative length/count、negative count、suru negative duration write/correction、quantity addition/removal、unit conversion、object negative adjunct entailment scopeは残ります。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
