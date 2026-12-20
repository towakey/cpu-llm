import json, os, ssl, urllib.request
content = '''【実験結果 #1067】after-particle movement quantity reorder（昨日測時台に2時間行った）

backlog残件だった canonical after-particle movement quantity inputを開けました。`昨日測時台に2時間行った` は verb stem `行き` の下にverbatim indexされ、canonical query(`昨日2時間測時台に行った？`)・bare query・recall全てがmemoryを否定する write-ack lying corruptionでした(verbatim fringe queryだけechoする中途半端な状態)。

設計: rejectではなく meaning-preserving reorderによるcoverage化。duration/length quantityはjapaneseで自由にfloatするため、topic前へのhoistは意味を変えません。`reorder_after_particle_movement_quantity` を `normalize_event_text` の時間語strip後に適用(write/query/correction/negative surrogate全てがこのnormalizerを通る)。topic charsetはcompanion/particle文字を除外するため `母と` やclock `10時に` をeatせず、adjunct保存が正しく効きます。count(`3回`)は別subsystemの意味論なので除外。副次効果: `車に2時間乗った`(honest fallbackだった)も意味保存でwrite可能に。negative `行かなかった`・future `行く`も同時開通。

実装注意: 最初 `_parse_event_write_impl` の先頭でreorderしたところ greedy topicが時間語 `昨日` をeatするcorruptionが発生。normalize_event_textの時間strip後に移して解消。

検証: game1067 fixture(deepcopy isolation。測時台は game1043-で確立済みfixture noun)。positive/negative/future、duration+length、companion/clock保存、fullwidth/へ/30分/2時間半、exact/ni-drop/bare/recall query echo、negative exact scope、correction lifecycleを pin。event suite 1667 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / memory scaling 49/49。CPU bench(warm): after-particle write avg 5.1ms vs pre-particle control 5.0ms、cost差なし。main 603ffc0。

残件: count after-particle(`測時台に3回行った`、count semantics別subsystem)、count quantity addition/removal、negative count quantity/correction、unit conversion、object negative adjunct entailment scope。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
