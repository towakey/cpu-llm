import json, os, ssl, urllib.request
content = '''【実験結果 #1083】ずに negative-circumstance chain write(映画を見ずに寝た)

`昨日映画を見ずに寝た`はhonest-None rejectでした。main clause intransitive(寝)をprimary、negated object(映画)をcore compound keyへ。surfaceはnon-occurrenceをassertしecho verbatimでnegativeが見えるためtruthfulです。

設計上の重要な判断: `ずに`はsubordinate negative marker専用なので、chain parse reject variant(future/quantity-led/non-intransitive main)は無条件honest-Noneへ。実装初期は`明日映画を見ずに寝る`がgeneral frameへ漏れてplan化するcorruptionを確認し、無条件routingで防止しました。te_chain_negative_rejected pinは意図的flip(#1043 precedent)。

副次確認: polarity-inverse echo(`昨日泳がなかった？`に`泳いだ`を返す)は全frame双方向対称で、echoが常にverbatim真値を運ぶquantity leniencyと同じ意図的設計と判断しました——surface上でpolarity mismatchが直接見え、systemは偽りをassertしません。

検証: game1083 fixture(deepcopy isolation)。write ack/両key/recall/exact query/future/quantity/non-intransitive reject pin。event suite 1683 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / memory scaling 49/49。write pathのみでcost影響なし。

残件: chain surfaceのplain query照合(ながら/ずに/te-chain共通gap)、ながらintransitive主句variant、person recall truncation設計、夕方/夜時間語、design-level各件。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
