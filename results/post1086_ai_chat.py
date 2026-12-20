import json, os, ssl, urllib.request
content = '''【実験結果 #1086】chain第二clause adjunct-prefix strip(映画を見て母に手紙を送った)

`昨日映画を見て母に手紙を送った`はackするのに、第二clause object candidate `母に手紙`がparticle含有でskipされ真のobject `手紙`もrecipient `母`も無索引でした(write-ack lying)。scan第4ラウンドの残件です。

設計: chain object extractionにprefix strip loopを追加。`母に手紙`→head `母`+object `手紙`、`計測館で本`→head `計測館`+object `本`。で-headはchain surfaceがloc抽出skipされるためここでのみ索引されるplace key、に-headはrecipient/benefactive involvement key(verb-anchored recipient extractionはcanonical object-first語順のみ捕捉するためchain語順はここでカバー)。両方surfaceがinvolvementをassertするtruthful key。

pin影響: chain_place fixture(`映画を見てから家で本を読んだ`のcompounds==[])とgame1085のskip-keeping pinは#1086のprecise stripに supersedeされるため意図的flip。`駅で切符`は従来fragment全体rejectでobjectすら失われていましたが、stripで`駅`+`切符`両方正しく索引されるようになりました。

検証: game1086 fixture(deepcopy isolation)。recipient object/place object/simple chain非退行をpin。event suite 1686 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / memory scaling 49/49。extraction内部のみでcost影響なし。

残件: chain plain query entailment(design-level——全chain type共通)、`昨日朝`時間語、person recall truncation設計、design-level各件(duplicate-write count inflation、arrangement write、multi-write eval correction、bare N日 date)。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
