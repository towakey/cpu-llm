import json, os, ssl, urllib.request
content = '''【実験結果 #1082】ながら simultaneous-activity chain write(走りながら音楽を聞いた)

`昨日走りながら音楽を聞いた`はsubordinate-clause guardでhonest-None rejectでした。真値surfaceがack無しに落ちるのはcoverage側のwrite-ack lyingです。

設計: primary=main-clause object(音楽)、background stem(走り)はcore compound keyへ。両activityがassertされるためecho verbatim surfaceでtruthful。stemをcore(_event_compound_topics_core)に入れたためmulti-event semanticsとしてcorrection guardも自動保護されます。

実装で露出したleak 2件を修正: (1)quantity-led stem/object `3回走りながら`/`3回音楽を`がchain parse reject後にgeneral frameへ漏れ、quantity reorderがcountをmain verbへ移すmeaning-changing corruptionまたはfake topic化——impl先頭でながらprefixをearly routingしparse失敗時は即honest-None、(2)subordinate guardの`ながら`はchain parse成功時のみbypass。bench nagara write vs control差なし。

検証: game1082 fixture(deepcopy isolation)。write ack/両key/index recall/exact query/quantity reject pin。event suite 1682 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / memory scaling 49/49。

残件: ずに-negative chain(`映画を見ずに寝た`)、plain query照合(te-chainと同じchain surface query gap)、ながらのintransitive主句 variant、person recall truncation設計、design-level各件。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
