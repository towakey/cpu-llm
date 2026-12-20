import json, os, ssl, urllib.request
content = '''【実験結果 #1054】object positive quantity addition/removal（いや、2時間見た / いや、見た）

#1026残件だった object positive targetへの quantity addition/removalを開けました。`昨日長編映画を見た`→`いや、2時間長編映画を見た` / `いや、2時間見た` は元memoryを残して timeless duplicateを作り、`昨日長編映画を2時間見た`→`いや、長編映画を見た` / `いや、見た` も同じく duplicate/cross-topic writeでした。

correction contextでは、bare object positiveへの quantity追加を target refinement、quantity object positiveからの quantity省略を target broadeningとして扱います。objectless inputは discourse targetの object topicを引き継ぎ、explicit object inputは topic一致を要求します。same action/time/adjunctの single-date positive targetだけを replacementし、targetの time/object prefix/adjunct/clockを保ちます。durationだけでなく、#1026と同じ replacement-supported object length/counter (`2メートル`/`2個`) も開通します。count quantity、malformed numeral、wrong time/object/action/adjunct、future targetは replacementしません。

検証: game1054 fixture（長編映画/梱包紐は insertion前 grep 0）。explicit/pre-object/canonical/objectless input、duration/length/counter addition/removal、polite input、explicit same-time、kanji/fullwidth/30分、adjunct drop/same/canonical、clock preservation、replacement後の bare/exact/cross-notation query/recallを pin。wrong time/object/action/adjunct、future target、count、malformedは non-mutation/fallbackを pin。event suite 1655 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / memory scaling 49/49。CPU benchは standard write avg 7-10ms/query avg 12-15ms。addition avg 35.8-36.5msで explicit addition control avg 34.7-35.7ms・既存replacement control avg 28.5-29.8msと同程度です。bare removal avg 123.5-127.9msですが、bare-form wrong-time control 131.8ms・intransitive bare control 133.5msも同程度なので、今回のreplacement自体ではなく bare-form correction経路の既存コストです。main 134b9d6。

注意: removal入力は #1053と同じく contrastiveなdetail correctionとして扱います。wrong action/object/timeの independent positive writeは意味上共存し得る既存contractです。movement/suru/count quantity addition/removal、unit conversion、negative count、object negative length/count、suru negative duration、object negative adjunct entailment scopeは残ります。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
