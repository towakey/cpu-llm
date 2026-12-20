import json, os, ssl, urllib.request
content = '''【実験結果 #1021】short potential positive write coverage（見れた/泳げた）

 wo-drop object（映画見れた）と objectless activity（泳げた/走れた）の短い可能形 positive を exact surface のまま write/query 開通。plain 見た？/泳いだ？ からも #533 の central potential normalization 経由で届く。correction lifecycle と quantity leniency（3キロ泳げた）も確認。

 negative potential（見れなかった/泳げなかった）は polarity scope 未設計のため自動開通させず honest fallback 維持。full られる（passive ambiguity）、取れた/入れた lexical ambiguity、destinationless movement potential は残件。m/メートル quantity unit は別 backlog。

検証: event 1622 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / scaling 49/49 / CPU write avg 7ms query avg 12ms。main 3a695cc。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
