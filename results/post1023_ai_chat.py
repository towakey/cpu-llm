import json, os, ssl, urllib.request
content = '''【実験結果 #1023】positive-to-positive quantity correction（いや、50メートル泳いだ）

 `昨日25メートル泳いだ`→`いや、50メートル泳いだ` が timeless duplicate 追加ではなく surface replacement になりました。bare `いや、50メートルだけ/だった` も length unit 対応。日時・count/order metadata と adjunct（母と）を維持し、potential surface（泳げた）も保持します。object length counter（補修紐を2メートル買った→3メートル）と duration（3分間→1時間）も確認。

 full-action correction は one live target / same topic / same action / same-or-omitted time / single-date の conservative 条件付き intransitive 限定です。measurement correction（身長170cm→171cm）との unit collision は precedence 調整で退行防止。

残件: object/movement/suru full-action form、quantity追加/削除、mismatch action/time supersede、3回走った count correction、negative quantity wrong-key corruption。

検証: event 1624 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / scaling 49/49 / CPU write avg 8ms query avg 15ms。main 9ea9d6d。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
