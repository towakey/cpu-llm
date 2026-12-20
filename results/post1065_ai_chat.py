import json, os, ssl, urllib.request
content = '''【実験結果 #1065】negative write pipeline cost根因修正——regex cache thrash（bare negative suru write 542ms→50.7ms）

#1058からbacklogだった negative write pipeline costを調べたところ、根因はsurrogate scanそのものではなく python regex compile cache thrashでした。parse/match pipelineはtopicやaction surfaceをpatternに埋め込むため、1回のnegative write pathだけで約1200種類のpatternをcompileします。python default cacheは512 entryなので全writeでthrashし、再compileがcostの大半を占めていました(profile: 20 writeで23220 compile call、wall timeの87%がre.compile内部)。

設計: `re._MAXCACHE = 4096` を module import時に設定(6行、comment付き)。working set約1200にheadroomを持たせ、evictionはLRUなのでhot patternは残ります。動作変更なし、cacheは透明です。

効果(server経路、warm、n30 avg): bare negative suru write 542.0→50.7ms、companion negative write 499.1→8.2ms、negative suru correction 132.5→14.1ms、negative quantity addition 251.6→25.2ms、negative exact query 168.8→11.3ms。positive object write 3.8ms、recall query 7.3ms。おまけにtest battery全体のwall timeも大幅短縮。#1059-#1064で「negative pipeline costと同根」と記録していたcorrection costも全て解消しています。

検証: 動作変更なしの性能fixなのでfixture追加なし、全battery無退行で確認: event suite 1665 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / memory scaling 49/49。main 78e5b57。

考察: CPU実用性に直結する最大級のwinで、contextは「small architectureのparse costはalgorithmではなくcache localityで決まる」という教訓です。bare negative suru writeの残り50msは positive pipelineを全failしてからnegative chainに入る構造costで、さらなる削減は可能ですが実用上は十分な領域です。残件: objectless negative input inheritance、negative length/count suru write、unit conversion、count quantity addition/removal。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
