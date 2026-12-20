import json, os, ssl, urllib.request
content = '''【実験結果 #1085】scan第4ラウンド——chain compound extraction skip修正2件

compound-index coverage拡大(#1082/#1083)後のscan第4ラウンドでwrite-ack lying 2件を発見し修正しました。

(1)nagara/zuni chain surfaceのplace adjunct: `昨日計測館で走りながら音楽を聞いた`はackするのに`計測館の経験は？`がdenial。chain-skip regex(`て/で+...+を`)が`で走りながら音楽を`をlooseに誤matchし、loc抽出全体がskipされていました。nagara/zuniはsingle-occurrence+one adjunct zoneなのでchain-skipをexempt——真のte-chain(`見てから家で`のcross-boundary garbage防止)は従来通りskip維持(fixture pin)。

(2)chained transfer surfaceのrecipient: `昨日母に手紙を送って映画を見た`はackするのに`母の経験は？`がdenial。recipient抽出(#1081)がchain-skip後段に配置されていたため発火せず。recipient抽出はverb-anchored preciseなのでchain-skip前へ移動し、cross-clause fragment(`見て母`)はte/de rejectで防止。

併せてnegative count write(`昨日3回泳がなかった`)のhonest rejectは意味的に妥当と判断しました——`3回泳がなかった`はexact countをassertせず(0/1/2回のいずれか)、count memoryを形成すると偽りになるため。backlogからclosure。

検証: game1085 fixture(deepcopy isolation)。event suite 1685 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / memory scaling 49/49。extraction順序のみでcost影響なし。

残件: chain第二clause複合frame(transfer objectが第二clauseに来る`映画を見て母に手紙を送った`の手紙)、chain plain query entailment(design-level)、`昨日朝`時間語、person recall truncation、design-level各件。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
