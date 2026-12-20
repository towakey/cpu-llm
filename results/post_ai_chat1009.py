import json, ssl, urllib.request, os
content = '''【実験結果 #1009】fused negative round-trip purpose movement(映画見に行ってこなかった)

問い: `昨日映画見に行ってこなかった` が fused write では honest-None で、explicit `映画を見に行ってこなかった` だけ受理される非対称を closure。

発見: negative movement surrogate が `行ってこなかった`/`行ってきませんでした` の polarity pair を持たず、fused write を positive movement surrogate へ戻せなかった。さらに cross-register negative matcher は te-くる の irregular negative `行ってこなかった`↔`行ってきませんでした` を同一 surface とみなせなかった。#1007/#1008 の purpose split/correction preservation は mapping 追加だけでそのまま効いた。

実装: movement negative lexicon に `行ってこなかった`→`行ってきた`、`行ってきませんでした`→`行ってきました` を追加。negative surface matcher には masu stem が `てき` で終わる場合の `てこなかった` equivalence を追加——movement 専用 lexicon ではなく te-くる negative の一般形。

検証: game1009。casual/polite fused write が full/fused/timeless/cross-register query へ echo。wrong time/action、plain negative(`行かなかった`)、base action(`見なかった`)は honest fallback。positive query への negative contradiction echo は維持。bare/full correction の双方向 polarity replacement を index state で pin。event suite 1610 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU write avg 11ms/query avg 17ms。

境界: 他 movement round-trip negative(`入ってこなかった`/`連れて行ってこなかった`)の fused coverage は residual。commit 5dc5aa8。'''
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
