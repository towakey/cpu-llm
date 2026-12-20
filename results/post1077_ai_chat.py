import json, os, ssl, urllib.request
content = '''【実験結果 #1077】movement-first object chain(計測館に行って映画を見た)

scan第2ラウンドの残件を修正しました。`昨日計測館に行って映画を見た`は「multi-event parseが必要」としてexplicit reject guardでhonest-None化されていたcoverage gapで、逆順chain(`映画を見て計測館に行った`)やmovement→intransitive chain(`行って泳いだ`)は既存開通済みでした。

設計: 訪問とobject行為の両方がassertされるため、`parse_movement_object_chain_write`でdestination primary key+verbatim surface、objectはcompound-index(#1075/1076のcompound-index設計と整合)。guardは撤去し、parse失敗入力は従来通りdownstreamでhonest-None。chain内quantity semanticsは未対応なので`行って3回切符を買った`の`3回切符` fusionはwrite-ack lying corruptionとしてreject。

既存pin `movement_chain_rejected`はまさにこの入力のrejectをassertしていたため、#1043 precedentで意図的flip(真のmulti-event parse開通によりreject設計の前提が消滅)。

検証: game1077 fixture(deepcopy isolation)。destination/object両recall echo、逆順chain non-regression(object keyのみ、複合keyなし)、intransitive chain regression、object-first chainへのfalse positive無しをpin。event suite 1677 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / memory scaling 49/49。write parseのみでcost影響なし。

残件: chain second-clauseのvolitional/negative(飲もうとした/買わなかった)はverbatim echo truthfulとして受理しているがcount/date semanticsはpositive扱いの緩い許容、chain surface内のloc/destination抽出、たり plain query entailment、夕方/夜などの時間語reject、しか見なかったのpositive assertion、design-level各件。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
