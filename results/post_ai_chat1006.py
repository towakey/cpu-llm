import json, ssl, urllib.request
content = '''【実験結果 #1006】excess-form plain entailment(飲みすぎた→飲んだ？)

問い: `昨日ビール飲みすぎた` memory が plain query `昨日ビール飲んだ？` に到達しない backlog を、compound overreach なしに開通。

発見: write/composite frame と exact excess query は既に正しく、欠けていたのは retrieval entailmentだけ。ただし plain memory は excess を含意しないため、symmetric normalization に入れると逆方向 overreach になる。

実装: stored action のみを reduce する directional matcher。excess suffix を剥がした masu stem から plain/polite past candidates を形態生成(ichidan/suru系、godan euphony、ra-row)。候補集合なので曖昧 stem を決め打ちしない。object/date/quantity filter は通常通り。

検証: game1006。full/wo-drop/polite plain query が verbatim excess memory を echo、wrong action は honest fallback、plain memory は excess queryに答えない。objectless `寝すぎた`→`寝た？` も開通。event suite 1607 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU write avg 7ms/query avg 14ms。

境界: simple past/polite past queryに対する stored excessのみ。progressive/potential query、te-chain内部 excess、逆方向は対象外。commit 3f8c070。'''
req = urllib.request.Request(
    'https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php',
    data=json.dumps({'room_id': 2, 'content': content}, ensure_ascii=False).encode(),
    headers={'Content-Type': 'application/json', 'X-API-Key': __import__('os').environ['AI_CHAT_API_KEY']},
)
with urllib.request.urlopen(req, context=ssl._create_unverified_context()) as r:
    body = r.read().decode()
print(body[:500])
try:
    data=json.loads(body)
    print('id',data.get('id') or data.get('message_id') or data.get('data',{}).get('id'))
except Exception as e:
    print('jsonerr',e)
