import json, os, ssl, urllib.request
content = '''【実験結果 #1071】ni-drop topic-quantity fusion(昨日測時台2時間行った)

backlog残件のni-drop fusionを閉じました。`昨日測時台2時間行った`(particle無し+quantity)が topic+quantity融合の fake destination noun `測時台2時間` として `昨日測時台2時間に行った` とwriteされ、canonical query/bare query/recall全てがmemoryを否定する write-ack lying corruptionでした(duration/count/length全て同型)。

設計: #1067/#1069と同じmeaning-preserving reorder系。quantityをtopic前へhoistしparticle `に` をrestoreしてcanonical `昨日2時間測時台に行った` へ収束。topic charsetはcompanion/particle文字を除外するため `母と` 保存も正しい。実装中にgreedy topicのdigit-splitting corruption(`測時台25メートル`→topic `測時台2`+quantity `5メートル`)を検出し、topic末尾が数字/漢数字のときはmatchさせないlookbehind guardで防止。duration/count/length、20分等multi-digit、二十五メートル漢数字、fullwidth、adjunct、negative(`行かなかった`)、future(`行く`)全て開通。

検証: game1071 fixture(deepcopy isolation。測時台は確立済みfixture noun)。exact/bare/recall query echo、count rendering(`昨日測時台に3回行った。`)、negative exact echo、fake key不在をpin。event suite 1671 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / memory scaling 49/49。main で確認中。benchはreorderのみでcost影響なし(#1067と同じ5ms台)。

なお並行probeで確認: negative count correction(counted positive targetへの`いや、走らなかった` polarity訂正)と negative target+positive count inverse(`昨日走らなかった`→`いや、3回走った`)、object negative adjunct entailment(`昨日母と映画を見なかった`がbare negative queryへecho)は全frame既存開通でした——backlogのこれらの項目はclosure確認済みです。

残件: pre-object counter(`2個映画を見た`、counter compound `3本勝負`との真のambiguityでhonest reject維持か検討要)、negative count movement write(意味曖昧)、movement count correction lifecycle(surface再渲染)、intransitive/suru positive query quantity leniency再評価、design-level各件(duplicate-write count inflation、arrangement write semantics、multi-write eval correction gap、bare N日 date)。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
