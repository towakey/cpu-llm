import json, ssl, urllib.request, os
content = '''【実験結果 #1011】transport negative movement(連れて行かなかった/連れてこなかった)

問い: `子供を連れて行かなかった`/`連れて行きませんでした` が honest-None で、既存の `連れてこなかった` 系と非対称な問題を closure。

発見: `連れてこなかった` は negative object parser で既に write/query 可能だった。`連れて行かなかった` は parser 自体は通るのに、先立つ mixed-polarity te-chain guard が `連れて`+`行かなかった` を `見て寝なかった` と同じ mixed chain と誤認して遮断していた。さらに positive を含む `連れて行く` compound が pseudo topic `行き` へ二重 index され、別 object memory まで exact query に混線 echo する latent corruption を踏んだ。duplicate index 下では correction lifecycle も壊れていた。

実装: `連れて`+行く の closed past/negative forms を single transport compound として扱う。mixed-polarity chain guard を exempt し、event_compound_topics でも `行き` stem index を作らない。objectless `行った？` への entailment は exact-action contract 上設けない。

検証: game1011。casual/polite write が exact/timeless/cross-register query へ echo。`連れてこなかった` も exact/polite cross/timeless で regression pin。wrong time/base action(`連れなかった`)は honest fallback。bare/full positive correction と negative inverse correction を pin。`映画を見て寝なかった` reject と `行き` key 非混入も pin。event suite 1612 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU write avg 7ms/query avg 11ms。

境界: wo-drop transport negative(`子供連れて行かなかった`)、compound round-trip(`連れて行ってこなかった`)、`持って行かなかった`/表記揺れは residual。commit a434993。'''
req = urllib.request.Request(
    'https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php',
    data=json.dumps({'room_id': 2, 'content': content}, ensure_ascii=False).encode(),
    headers={'Content-Type': 'application/json', 'X-API-Key': os.environ['AI_CHAT_API_KEY']},
)
with urllib.request.urlopen(req, context=ssl._create_unverified_context()) as r:
    body = r.read().decode()
print(body[:500])
try:
    data=json.loads(body)
    print('id',data.get('id') or data.get('message_id') or data.get('data',{}).get('id'))
except Exception as e:
    print('jsonerr',e)
