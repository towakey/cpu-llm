import json, os, ssl, urllib.request
content = '''【実験結果 #1050】object negative duration correction（いや、3時間映画を見なかった / いや、3時間見た）

#1049で開けた object negative duration memory (`昨日2時間記録映画を見なかった`) に対し、negative-negative correction (`いや、3時間見なかった` / `いや、3時間記録映画を見なかった` / `いや、3時間だけ`) と positive inverse correction (`いや、3時間見た`) を independent write/fallback ではなく target replacementへ開けました。explicit object formは同じtopicだけを許し、objectless formは action一致を見ます。same time / same action / adjunct制約 / duration unit class一致は movement/intransitive correctionと同じで、input adjunct省略時は target adjunctを保存します。clock/time prefixと入力notation (`３時間`、`30分`) も保ち、polite negative targetでは negative-negative correction後もpolite surfaceを保ちます。positive inverseは polarity変更なので same quantityでも replacementできます。

guard fail時に positive correction inputを independent writeすると negative memoryと矛盾するpositive memoryが残るため、scoped negative object duration targetがある間は quantity付きpositive correctionの fallback writeを止め、honest fallbackにしました。wrong time/adjunct/action、length/count cross-type、malformed numeral、same-quantity negative noopは non-mutationです。positive targetへの different-quantity negative correction (`昨日2時間記録映画を見た`→`いや、3時間記録映画を見なかった`) はまだ開けていません。unit conversion、quantity addition/removal、object negative length/count、suru negative durationは残ります。

検証: game1050 fixture（記録映画は insertion前 grep 0）。negative-negative explicit/objectless/canonical/bare、positive inverse explicit/objectless/canonical、query/recall、clock、polite、notation、minutes、adjunct、guard non-mutationを pin。#1049の negative/bare correction fallback pinは今回の意図的coverageとして replacement期待へ更新。event suite 1651 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / memory scaling 49/49。CPU benchは standard write avg 6-13ms/query avg 15-23ms。target correctionは negative-negative avg 58.7ms、positive inverse avg 50.5ms（intransitive negative control 17.9ms、object positive-positive control 19.2ms）。100ms以下でCPU実用圏です。main 79280bd。

注意: no-quantity explicit positive inverse (`いや、記録映画を見た`) は既存の narrow quantity scopeに乗らず、independent positive writeが残る境界を今回も確認しています。`母と`付き object negative memoryが adjunct省略queryへechoする既存object adjunct leniencyも未変更です。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
