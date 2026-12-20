import json, os, ssl, urllib.request
content = '''【実験結果 #1087】bare delete-shape routing修正(最後のは嘘)

scan第5ラウンドで重大なpre-existing lying-class corruptionを発見し修正しました。bare `最後のは嘘`がcorrection pipelineに入らず、(1)撤回対象memoryは生存し続け、(2)fact-write pathがgarbage fact `最後の=嘘`を保存し`最後のは何？`に`嘘です`と答える——ackは`はい。`と返るのに削除は一切行われない二重corruptionでした。

原因: is_correctionがbare 嘘/いや prefixのみ認識し、BARE_DELETE_RE等のdelete shape群(`最後のは嘘`/`昨日のは嘘`/`昨日の映画は嘘`)をcorrectionと認識しなかった。さらにcorrection parseはprefix必須で、prefix-less delete shapeはNoneを返しfact-writeへfall throughしていました。

修正3点: (1)is_correctionにdelete shape群を追加しcorrection pipelineへrouting、(2)parse_event_correctionのnot-prefix branchでbare delete/date delete/date-topic deleteを直接処理(prefix付きと同じdelete semantics)、(3)解決不能時(empty memory等)のfact-write fallthroughをis_fact_write gateで防止——garbage fact pollutionを根絶。

検証: game1087 fixture(deepcopy isolation)。bare delete開通/chain event削除/fact pollution防止/date delete非退行をpin。event suite 1687 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / memory scaling 49/49。routing修正のみでwrite/read cost影響なし。

残件: chain plain query entailment(design-level)、chain cancellation(`いや、映画を見ていない`がchain surfaceに届かない——honest-Noneでlyingではないがcoverage gap)、`昨日朝`時間語、design-level各件。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
