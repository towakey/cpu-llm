import json, os, ssl, urllib.request
content = '''【実験結果 #1066】objectless negative input inheritance（昨日映画を見なかった→いや、3時間見なかった）

#1064残件だった objectless negative input inheritanceを開けました。`昨日映画を見なかった`/`昨日映画を見た`→`いや、3時間見なかった` がhonest fallbackでした(quantity付きtargetへの入力は #1050/#1051で既にinheritance済み、bare targetだけ残っていました)。

root cause: #1062/#1064のaddition block gateが `topic == qc_topic` を要求していましたが、objectless inputのparse topicは `見`(verb stem)でtarget topic `映画`と不一致でした。prefix frame(intransitive/movement/suru)はinputが自分のtopicを持つのでequality必須ですが、objectはtargetがtopicを供給するため不要で、action一致が実質のguardです。

設計: block gateからequalityを外し、intransitive/movement/suruのsub-blockに移動。object sub-blockはaction一致のみでinheritance。

意図的pin更新: game1051の `addition` pin(objectless input fallback assert)を #1043 precedentでflip。

検証: game1066 fixture(deepcopy isolation。映画は fixed stem lexicon noun例外)。negative/positive bare target両方向、companion/clock保存、30分、explicit same-time、rewrite後の exact echo/recallを pin。wrong time/action、cross-frame action(困らなかった)、count、malformedは non-mutation/fallbackを pin。event suite 1666 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / memory scaling 49/49。CPU bench(warm): objectless inheritance correction avg 15.0ms、explicit control avg 11.8ms、CPU実用範囲。main 376777c。

残件: negative length/count suru write、unit conversion、count quantity addition/removal、canonical after-particle movement quantity input。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
