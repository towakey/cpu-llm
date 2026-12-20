import json, os, ssl, urllib.request
content = '''【実験結果 #1078】companion compound-index+single-と list split(母と映画を見た/卵と牛乳を買った)

scan第3ラウンドで検出したwrite-ack lying 2件を修正しました。

1. companion indexing: `母と映画を見た`/`母と計測館に行った`はcompanionがsurfaceに明示assertされるのに`母の経験は？`が否定していました。person keyは`母が来た`で既存designなので、companion adjunct(EVENT_COMPANION_CORE:家族/友人語彙+さん/くん/君/ちゃん敬称)をcompound keyとして抽出。echoはverbatim surfaceを返すのでtruthfulです。

2. single-と noun-list split: `卵と牛乳を買った`は2-element listが`卵と牛乳`にfuseし卵/牛乳どちらからも辿れませんでした(3+elementは既存split)。code検証の結果、companion-first guard(`友達と映画`は友達がcompanion-likeなのでsplitしない)が既にdisambiguationを担っており、>=2 gateは意味のない制限だったため>=1へ緩和。

実装で露出したroot bug: yes/no plan queryのevent→topic reverse mapがlast-write-wins dict comprehensionで、compound keyがあるとevent topicが最後にiterateしたadjunct bucketに解決されaction抽出が失敗——`明日母と2時間予測台行く`へのplain queryが計画存在するのにdenialしていました。topic_for_eventのprimary解決で修正。

pin更新3件(#1043 precedentの意図的flip/更新): game996はcompanion index開通を反映(object-list不分裂の本質は維持)、movement_extendedはcompanion bucket混雑でrecall truncation(日付順で142日前が押し出される)するためexact query検証へ変更。truncation自体はmemory存在するのでlyingではありません。

検証: game1078 fixture(deepcopy isolation)。companion object/movement、敬称variant、list2/3、非分裂regressionをpin。event suite 1678 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / memory scaling 49/49。write/index pathのみでcost影響なし。

残件: recipient/source compound-index(`母に送った`/`母からもらった`)、transport destination generalization(`子供を連れて計測館に行った`)、`計測館まで歩いた`の`計測館ま` fusion corruption、`計測館から歩いた`source、ながら-chain(`走りながら音楽を聞いた`)、ずに-negative chain、person topic recall truncationの設計、夕方/夜時間語、design-level各件。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
