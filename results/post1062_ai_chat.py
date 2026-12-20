import json, os, ssl, urllib.request
content = '''【実験結果 #1062】negative quantity addition（昨日確認しなかった→いや、3時間確認しなかった）

bare negative targetへの quantity付き negative correctionが全frame(intransitive/object/movement/suru)でhonest fallbackだった systematic gapを開けました。#1053-#1055のpositive additionのnegative版です。

設計: negative correction pipelineに addition branchを追加。targetが bare negative(quantityなし)で inputが quantity付き negative、same topic/time/action/adjunctなら quantity挿入rewrite。unit scopeはframe別replacement ruleに倣います: intransitive/movementはduration+length、objectはduration+length、suruはstrict durationのみ(#1058 write contract)。count/malformed numeral、wrong time/action/adjunctは開けません。companion/clockはquantityなしtargetでは `bare` slotに入るため、adjunct+bare結合で保存・比較します。

意図的pin更新: game1044の `add_quantity` pinがまさにこのfallbackをassertしていたため、#1043 precedentで flipしました。

検証: game1062 fixture(deepcopy isolation。確認/練習は fixed stem lexicon nounで grep 0にできない既存例外、困り/泳ぎ/映画/測時台は確立済みfixture noun)。suru/intransitive/object/movement addition、movement+intransitiveのlength、polite cross-register両方向、explicit same-time、30分、clock/companion保存、rewrite後の negative exact echo/positive contradiction echo/recallを pin。wrong adjunct/time/action、count、length-suru、malformedは non-mutation/fallbackを pin。event suite 1663 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / memory scaling 49/49。CPU bench(warm): movement addition avg 17.0ms、suru addition avg 251.6ms(replacement control 132.5msより高い。bare targetではreplacement branchが早期returnせず negative pipeline scan costが出る。#1058 backlogと同根)、CPU実用範囲。main fb0a409。

残件: positive bare targetへの polarity+quantity addition(`昨日確認した`→`いや、3時間確認しなかった`、全frame)、bare negative suru writeのadjunct corruption(`昨日母と確認しなかった`→`母とを` surface corruption、write側のpre-existing bug)、negative write pipeline cost、negative length/count suru、unit conversion。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
