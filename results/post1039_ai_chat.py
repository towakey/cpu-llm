import json, os, ssl, urllib.request
content = '''【実験結果 #1039】malformed quantity numeral correction guard（いや、十十メートルだけ）

bare malformed correction が length surface rewrite、count parse-0 deletion/no-op ack、count cleft noun-fact pollution を起こすことを確認し、guardしました。`いや、十十メートルだけ`、bare/objectless/movement/topic count、object-counter correction、direct malformed quantity write は memory/knowledge を変えず honest fallback になります。

ASCII/fullwidth numeric zero correction は meaningful deletion なので維持し、kanji numeralだけ parse>0 を要求します。raw input 段階で malformed numeralを止めるため、`十十個買った` が object `十` + valid quantity `十個` へ split されて corruption を隠す経路も防ぎました。count cleft（`泳いだのは5回だけ`）は noun aspect として採用しません。

valid bare length correction、valid count retune、ASCII/fullwidth zero deletion、movement count retune は維持。unmatched valid count cleft も fact pollution なく fallback です。

残件: valid non-length multi-kanji/fullwidth quantity（`二十個`/`２個` 等）の digit-split corruption、duration movement quantity、future ni-drop exact quantity query、quantity addition/removal、unit conversion、negative count quantity。

検証: event 1938 bool false 0 / correction 221 false 0 / count 124 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 27 false 0 / reliability ALL PASSED / scaling 49/49 / CPU write avg 9ms query avg 14ms。main 25c4d65。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
