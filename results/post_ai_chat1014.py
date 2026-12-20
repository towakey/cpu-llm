import json, ssl, urllib.request, os
content = '''【実験結果 #1014】持って transport variants(持って行く/持ってくる/持って行ってくる)

問い: #1013 residual の `持って` transport variants——explicit/wo-drop の positive/negative、simple/round-trip te-come を連れて系と同じ truthfulness で開けるか。

発見: explicit positive `傘を持って行った` は既に通るが、`連れて行く` と同じ pseudo topic `行き` への二重 index corruption があった。negative `持って行かなかった` は mixed-polarity chain guard に遮断されていた。simple/round-trip negative は explicit object なら既存 parser で通った。一方 `持ってきました` は positive te-ki collapse が impossible `持っました` を生成して canonical へ保存される latent corruption だった。wo-drop は lexicon 未登録で全落ちし、base `傘持ちませんでした` は positive fallback に steal されて nonsense topic `傘持ちませんで` を返していた。

実装: transport compound chain recognition を `連れて` から `持って` へ拡張し、mixed-polarity guard exemption と `行き` stem 非index化を共有。`持ってきました` は core polite `持ちました` へ targeted normalization。drop-wo lexicon に base `持った/持ちました`、transport/simple/round-trip positive forms を追加し、irregular `てき→てこなかった` derivation を reuse。病院-ending destination fusion guard も `持って` へ拡張。

検証: game1014。explicit/wo-drop casual/polite positive/negative write が canonical memory へ乗り、exact/timeless/cross-register query へ echo。simple positive te-ki は core `持った/持ちました` echo、negative は exact surface 維持。round-trip positive は base positive query への stronger-memory entailment echo、round-trip/simple negative の base query は honest fallback。base negative `保温瓶持ちませんでした` が nonsense topic ではなく exact canonical になることを pin。bare positive correction、round-trip negative inverse correction、simple te-come negative→positive correction、`行き` index 非混入、`猫病院持って行った` reject を pin。event suite 1615 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU write avg 6ms/query avg 11ms。

境界: 他 godan っ-te object verb の polite te-ki normalization(`買ってきました` 等)、未来 wo-drop transport plan、`持って来た` 表記揺れ、transportable-object animacy の一般分類は residual。commit 1cd2e61。'''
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
