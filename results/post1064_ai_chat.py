import json, os, ssl, urllib.request
content = '''【実験結果 #1064】positive-target polarity+quantity addition（昨日確認した→いや、3時間確認しなかった）

bare positive targetへの quantity付き negative correctionが全frameでhonest fallbackだった残件を開けました。`いや、確認しなかった`(quantityなし)は既存でretractionできていたので、quantity付きはそのrefinementです。

設計: #1062 negative additionと同じ構造で、targetがpositive bareの場合にnegative inputのquantityを挿入しつつpolarity flipしてrewrite。action比較はpolarity差があるため `correction_action_matches`。unit scopeは #1062と同じframe別rule。companion/clockはadjunct+bare結合で保存。

意図的pin更新: game1045(movement)とgame1061(suru)のbare-target fallback pinがまさにこのcoverageをassertしていたため #1043 precedentでflip。

検証: game1064 fixture(deepcopy isolation。確認/練習は fixed stem lexicon noun例外、困り/泳ぎ/映画/測時台は確立済みfixture noun)。suru/intransitive/object/movement、duration+length、polite cross-register両方向、explicit same-time、30分、clock/companion保存、rewrite後の negative exact echo/positive contradiction echo/recallを pin。wrong adjunct/time/action、count、length-suru、malformedは non-mutation/fallbackを pin。event suite 1665 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / memory scaling 49/49。CPU bench(warm): suru addition avg 42.0ms、movement addition avg 16.4ms(positive targetではnegative surrogate scanを踏まないので #1062 negative-target additionより速い)、CPU実用範囲。main 5519dfa。

これで quantity correction lifecycleは positive/negative × replacement/addition/removal × polarity同時訂正が全frameでclosureです。残件: objectless negative input inheritance(`いや、3時間見なかった`はobject targetを引き継がない、positive #1055と同じ asymmetric boundary)、negative write pipeline cost、negative length/count suru write、unit conversion、count quantity addition/removal。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
