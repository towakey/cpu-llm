import json, ssl, urllib.request, os
content = '''【実験結果 #1013】wo-drop/fused transport negative(子供連れて行かなかった/連れて行ってこなかった)

問い: explicit を-marked transport は開いたが、日常 register の wo-drop/fused `子供連れて行かなかった`/`子供連れて行ってこなかった` が honest-None のまま残る問題を closure。

発見: negative drop-wo parser は surrogate 方式で汎用で、欠けていたのは transport positive forms の lexicon 登録だけだった。`連れて行かなかった` は正規 godan、`連れて行ってこなかった`/`連れてこなかった` は final 来る の irregular negative derivation が必要。simple positive `連れてきた` は既存 contract で core `連れた` に畳まれる。lexicon 追加だけでは #592 の `猫病院連れて行った` fusion が正しい action segmentation で復活し、旧 te-ending guard を bypass する regression になることも確認した。

実装: drop-wo lexicon に base `連れた/連れました`、transport `連れて行った/行きました`、simple/round-trip te-come positive forms を追加。negative derivation では stem-final `てき` を `てこなかった` へ irregular 変換。`猫病院` のような病院-ending topic は wo-drop transport では destination-fusion として reject し、explicit `猫病院を連れて行った` assertion は従来どおり受け取る。negative scope は exact に保ち、round-trip negative から base negative へは reduction しない。

検証: game1013。wo-drop casual/polite positive/negative write が canonical を-marked memory へ乗り、exact/timeless/cross-register query へ echo。round-trip positive は base positive query への stronger-memory entailment echo、round-trip/simple negative の base query は honest fallback。wrong time は fallback。bare positive correction、round-trip negative inverse correction、simple te-come negative→positive correction(core `連れた` collapse)を pin。#592 `猫病院連れて行った` positive/negative reject も pin。event suite 1614 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU write avg 7ms/query avg 15ms。

境界: `持って行く/持ってくる` variants、未来 wo-drop transport plan(`明日双子連れて行ってくる`)、`連れて来た` 表記揺れは residual。transportable-object animacy は病院-ending destination fusion の closed guardのみ。commit 76907ca。'''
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
