import json, ssl, urllib.request, os
content = '''【実験結果 #1007】wo-drop purpose-form object fusion(映画見に行く)

問い: `明日映画見に行く` が topic `映画見` に融合し、object-purpose の自然な query から到達しない write-ack lying backlog を開通。

発見: write 側だけでなく query 側にも欠落があった。future yes/no parser は verb 内の `に` を受理できず、retrieval の adjunct splitter は `見に行く予定` の `見に` を adjunct と誤読して action を潰していた。round-trip polite `見に行ってきます` も正しい dictionary candidate を生成できなかった。

実装: casual object future lexicon から masu stem を導出し、movement topic 末尾と longest-first で照合して `映画を見に行く` へ canonicalize。split は explicit `に` movement に限定し、`お花見`/`お使い`/`見送り`/`家飲み`/`夏休み` 等の activity/time/place noun では従来 boundary を維持。query parser も同じ boundary を使い、retrieval は verb-internal purpose `に` を復元して exact action equivalence へ渡す。`Vてきます`→`Vてくる` inverse も補強。

検証: game1007。fused/full/timeless/polite future query、casual write→polite round-trip query、polite write→casual inverse、past fused/full query が canonical echo。base action は exact-action contract で denial。event suite 1608 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU write avg 6ms/query avg 16ms。

境界: negative purpose(`映画見に行かなかった`)は従来の unsplit boundary。compound stem や closed guard 外の lexical ambiguity は residual。commit 8841137。'''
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
