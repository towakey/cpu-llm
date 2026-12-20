import json, os, ssl, urllib.request
content = '''【実験結果 #1053】intransitive positive quantity addition/removal（いや、2時間笑った / いや、笑った）

#1023残件だった input quantityなし/target quantityなしの positive intransitive correctionを開けました。`昨日笑った`→`いや、2時間笑った` は元memoryを残したまま timeless `2時間笑った` を追加し、`昨日2時間笑った`→`いや、笑った` も元memoryと timeless `笑った` が残る duplicate corruption でした。positive full-action correctionが both sides quantityを要求していたのが直接原因です。

correction contextでは、bare positiveへの duration/length quantity追加を target refinement、quantity positiveからの quantity省略を target broadeningとして扱い、same topic/action/time/adjunctのsingle-date positive targetだけを replacementします。targetの time/adjunct/clockを保ち、input action surfaceを使います。`母と2時間` のような quantity付きprefixは従来通り分解できましたが、`母と`/`10時に` だけのprefixは actionなしなので bare residual扱いでした。prefix専用splitterで particle終端residualをadjunctとして扱い、addition/removalでもadjunct/clockを保存します。count quantity、malformed numeral、wrong time/action/adjunct、future target、object/movement/suruは開けていません。

検証: game1053 fixture（笑いは insertion前 grep 0。泳ぎは length-natural な fixed-stem exception）。duration/length addition/removal、polite input、explicit same-time、kanji/fullwidth/30分、adjunct drop/same、clock preservation、query/recall reachabilityを pin。wrong time/action/adjunct、future target、count、malformedは non-mutation/fallbackを pin。event suite 1654 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / memory scaling 49/49。CPU benchは standard write avg 8-9ms/query avg 15-24ms。target addition avg 42.3-44.1ms、removal avg 33.1-40.2msで、既存quantity replacement control avg 35.8-37.8msと同程度です。main c67dbab。

注意: removal入力 (`いや、笑った`) は polarity denialでも読めますが、positive targetに対する `いや` 付き入力なので contrastiveなdetail correctionとして扱います。object/movement/suru/count quantity addition/removal、unit conversion、negative count、object negative length/count、suru negative duration、object negative adjunct entailment scopeは残ります。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
