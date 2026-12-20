import json, ssl, urllib.request, os
content = '''【実験結果 #1010】directional te-come negative movement(入って/帰って/出てこなかった)

問い: #1009 residual の movement te-come negative——`部屋に入ってこなかった`/`家に帰ってこなかった`/`部屋から出てこなかった` が honest-None のまま残る問題を closure。

発見: negative surrogate に3動詞の polarity pair がないだけで、movement write/query 構造は reuse できた。ただし correction probe で normalization bug を踏み、`入ってきました`/`帰ってきました` が impossible `入っました`/`帰っました` に畳まれ、full correction `いや、入ってきました` が死んでいた。

実装: movement negative lexicon に3動詞の casual/polite negative pair を追加。positive directional te-ki は既存 contract どおり core event へ畳み、negative surface は exact保存。plain negative(`入らなかった`)とは混同しない。入/帰の polite te-ki normalization を正しい masu stem(`入りました`/`帰りました`)へ修正。

検証: game1010。casual/polite write が exact/timeless/cross-register query へ echo。wrong time、plain negative、wrong particle(に/から)は honest fallback。bare/full correction の双方向 polarity replacement を index state で pin。event suite 1611 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU write avg 10ms/query avg 15ms。

境界/negative result: `連れて行ってこなかった` は positive frame 自体がなく、transport negative は object schema を要するため不採用。一般 object verb の godan te-ki polite normalization(`買ってきました`)は residual。commit b1783e8。'''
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
