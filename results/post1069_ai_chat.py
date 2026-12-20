import json, os, ssl, urllib.request
content = '''【実験結果 #1069】count after-particle movement reorder + count correction行き先照合bug修正

#1067の残件だった `測時台に3回行った`(count after-particle)を開けました。`行き` stem下にverbatim indexされ canonical query/recall全否定のwrite-ack lying corruptionで、#1067と同じく意味保存reorderでcanonical pre-position `昨日3回測時台に行った`へ収束。`3回`は数詞必須なので `毎回`/`今回`を誤ってeatしません。exact/ni-drop/bare/recall/`何回` query echo、adjunct(母と)保存、future全て開通。negative count write(`行かなかった`)はcanonical path自体がhonest rejectのためcoverage外(lyingはしない)。

重要な副次発見: game1028のpin競合を調べたところ、#1069とは独立なpre-existing lying-class bugを露出しました。count correction `いや、5回観察小屋に行った`(行き先違い)が計測館memoryのcountを5へ書き換えるcorruption。full-action count correction経路でmovement inputの行き先(fc_topic)が一切照合されておらず、game1028のwrong_destination pinはafter-particle入力がreorder無しでは偶然parse失敗していたためpassしているだけでした。root fix: input_kind==movementのときfc_topic==topicを必須化。objectless `いや、5回行った`のleniencyは維持。修正後は行き先違いinputはcorrectionにならず(新規writeとして扱われる既存fallback挙動)。

検証: game1069 fixture(deepcopy isolation。測時台は確立済みfixture noun)。event suite 1669 bool false 0(game1028も真のrejectionでpass) / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / memory scaling 49/49。main c8716c6。benchはreorderのみでcorrection/write costに影響なし(#1067と同じ5ms台)。

残件: negative count movement write(canonical path自体がhonest reject)、count quantity addition/removal、movement count correction lifecycle(`いや、5回`でcount更新は動くがsurface再渲染の整理)、intransitive/suru positive query quantity leniency再評価、pre-object/objectless counter ambiguity、object negative adjunct entailment scope。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
