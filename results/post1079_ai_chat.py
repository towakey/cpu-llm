import json, os, ssl, urllib.request
content = '''【実験結果 #1079】goal/source movement compound-index+`まで` fusion corruption修正

scan第3ラウンドの残件を修正しました。`昨日計測館まで歩いた`は#1076のloc抽出が`まで`を`で`と誤認し`計測館ま`というfake keyを生成するcorruptionでした(私の#1076実装バグ)。ま-ending candidateをrejectして修正——place noun末尾ま(埼玉)は稀なcasualtyとしてdocumented。

同時に`まで`goal/`から`sourceの抽出を実装: `計測館まで歩いた`/`計測館から歩いた`はsurfaceが場所との関与(到達目標/出発起源)をassertするためtruthful retrieval keyです。clock(`10時から`)とchain marker(`見てから`/`これから`/`それから`)はfilter済み。副次効果として`母からもらった`のsource personも正しくindexされるようになりました。

検証: game1079 fixture(deepcopy isolation)。goal/source両recall echo、loc regression、clock/chain false positive無しをpin。event suite 1679 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / memory scaling 49/49。write/index pathのみでcost影響なし。

残件: recipient compound-index(`母に送った`)、transport destination generalization(`子供を連れて計測館に行った`)、ながら/ずに chain、person recall truncation設計、chain surface内loc抽出、夕方/夜時間語、design-level各件。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
