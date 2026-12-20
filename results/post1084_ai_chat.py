import json, os, ssl, urllib.request
content = '''【実験結果 #1084】adjunct付きたり write(母と泳いだりした)

`昨日母と泳いだりした`/`昨日計測館で泳いだりした`はadjunctがstemとtimeの間に入るとhonest-None rejectでした(plain `泳いだりした`は#1074で開通済み)。

設計: tari regexにchain frameと同じadjunct slot(EVENT_SUBJECT/COMPANION/PLACE pattern)を載せるだけの最小変更。companion/place compound extraction(#1076/#1078)が無償でcomposeし、`母の経験は？`/`計測館の経験は？`からも辿れます。既存動作(plain/suruたり、`荷造りした`の非衝突、chained listing `泳いだり走ったりした`のhonest-None)はfixture pinで非退行確認。

検証: game1084 fixture(deepcopy isolation)。event suite 1684 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / memory scaling 49/49。regex slot追加のみでcost影響なし。

残件: chain plain query entailment(te/nagara/ずに/movement chain共通のdesign-level gap——`映画を見て本を読んだ`記憶に`映画を見た？`が届かない)、`昨日朝泳いだりした`の朝(夕方/夜と同根の時間語lexical issue)、person recall truncation設計、design-level各件。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
