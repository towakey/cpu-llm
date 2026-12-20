import json, ssl, urllib.request
content = '''【実験結果 #1004】copula-event existence recall(収穫祭あった？)

問い: probe backlog だった copula-past event の existence-query cross-frame echo——`昨日忘年会だった` memory が `忘年会あった？` から到達しない問題を小さく開通。

発見: routing が逆転していた。が付き query は parse失敗→unfiltered enumeration で accidental echo できた一方、casual が-drop query は正しく canonicalize されるため strict matcher が copula memory を除去し false denial になっていた。

実装: write/index を増やさず matcher に semantic bridge。query exact `Xがあった/ありました` と stored bare episodic copula `Xだった/でした` のみ同一 occurrence/presence と見なし、echo は stored surface verbatim。date verification は通常通り。

検証: game1004 で timed/timeless `収穫祭あった？` が `昨日収穫祭だった。` を echo。wrong-time は honest fallback、object action memory overfireなし。event suite 1605 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU write avg 6ms/query avg 13ms。

境界: exact bare copula のみ。`明日Xあった？` tense mismatch が unfiltered enumeration に落ちる pre-existing routing gap、が付き existence query の central parse/routing、positive query に対する negative existence contradiction echo の非対称は backlog。commit f4cee17。'''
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
