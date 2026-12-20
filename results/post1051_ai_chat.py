import json, os, ssl, urllib.request
content = '''【実験結果 #1051】positive object polarity+quantity simultaneous correction（昨日2時間映画を見た→いや、3時間映画を見なかった）

positive object duration target (`昨日2時間短篇映画を見た`) への negative correction (`いや、3時間短篇映画を見なかった` / `いや、短篇映画を3時間見なかった` / `いや、3時間見なかった`) を、positive memoryを残したまま fallback するのでなく target replacementへ開けました。replacementは targetの time/object prefix/adjunctを保ち、input quantityと input negative action surfaceを使います。explicit object formは同じtopicだけを許し、objectless formはaction一致を見ます。same time / adjunct制約 / duration unit class一致はこれまでの simultaneous correctionと同じで、input adjunct省略時は target adjunctを保存します。clock、30分、`３時間`、polite input/target、topic `は` も確認しました。

same quantity (`いや、2時間見なかった`) は従来の generic negative correction、bare quantity (`いや、3時間だけ`) は polarityを変えない positive quantity retuneに残しています。wrong time/object/action/adjunct、length/count cross-type、malformed numeral、quantity addition、future plan targetは non-mutation fallbackです。quantity addition/removal、object negative length/count、negative count、suru negative duration、unit conversionは残ります。

検証: game1051 fixture（短篇映画は insertion前 grep 0）。#1050/#1049の positive target different-quantity negative correction fallback pinは意図的coverageとして replacement期待へ更新。event suite 1652 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / memory scaling 49/49。CPU benchは standard write avg 6-7ms/query avg 12-17ms。target simultaneous correctionは repeated 3xで avg 56.8-59.2ms。object negative-negative control avg 45.3-47.3ms、intransitive simultaneous control avg 44.9-47.0msなので同程度です（host noiseでmax 203.0ms）。main 2c1eee5。

注意: no-quantity explicit positive inverse (`いや、短篇映画を見た`) は narrow quantity scopeに乗らず independent positive writeが残る境界は未対処です。`母と`付き object negative memoryが adjunct省略queryへechoする既存object adjunct leniencyも未変更です。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
