import json, os, ssl, urllib.request
content = '''【実験結果 #1073】postposed wo-drop suru quantity reorder(昨日確認3回した)

write-ack lying scanで3件の corruption候補を発見し、最小の1件を修正しました。`昨日確認3回した`(wo-drop suru+postposed quantity)が digit-split object化 `確認3を回した` または fake topic fusion `確認2時間`/`確認25メートル` としてwriteされ、recall/canonical query全てが否定するlying corruptionでした(予約/練習等同型)。

設計: #1067/#1069/#1071と同じmeaning-preserving reorder系第4弾。`reorder_postposed_suru_quantity`でquantityをsuru noun前へhoistしcanonical `3回確認した`/`2時間確認した`へ収束。#1071と同じdigit-split guard(topic末尾数字拒否)。duration/count/length、adjunct(母と)保存、multi-noun(予約)全て開通。negative count(`確認3回しなかった`)はcanonical pathのhonest rejectへ収束(corruptionしない)。object frame `映画を3回見た`は無変更。

scanで発見した残り2件はbacklogへ: (1)`映画を見に計測館に行った`のpurpose-form movementがdestination key `計測館`にcompound-indexされず`計測館の経験は？`が否定、(2)intransitive たり-form `泳いだりした`がfake topic `泳いだり`へcorruption(object frame `映画を見たりした`は開通済み)。

検証: game1073 fixture(deepcopy isolation。確認/予約は確立済みfixture/lexicon noun)。count/duration/length reorder、adjunct保存、exact/recall echo、negative honest収束、plain/object regressionをpin。event suite 1673 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / memory scaling 49/49。write normalizerのみの変更でcost影響なし(5ms台維持)。

残件: 上記scan 2件、count lifecycle根本(surface化石count rewrite設計)、pre-object counter ambiguity、negative count movement write、intransitive/suru positive query quantity leniency再評価、design-level各件(duplicate-write count inflation——probeでcasual variant再報告のcount 3x inflationを確認、discourse-aware re-report detection必要)。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
