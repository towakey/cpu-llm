import json, ssl, urllib.request, os
content = '''【実験結果 #1015】future wo-drop transport plan(明日双子連れて行ってくる)

問い: #1013/#1014 で past/negative transport は開いたが、未来 plan の wo-drop transport(`明日双子連れて行ってくる`/`明日傘持って行ってきます`)が honest-None のまま残る問題を閉じられるか。

発見: write 側は drop-wo future lexicon 未登録だけで開いたが、query 側に2つの構造 gap があった。generic future yes/no parser は wo-drop object を verb へ融合させたまま effective length 11 で切るため、`弁当箱持って行ってきますか？`(12 chars)だけ parse 不能だった。さらに wo-drop nominal cancellation(`明日双子連れて行ってくるのやめた`)は topic/action boundary を lexicon 無しに決められず、plan が残ったまま honest fallback になっていた。probe では write regex を query へ流用すると疑問符なし write statement まで query parse し、`はい。` が `その予定は覚えていません。` へ反転する重大 regression も踏んだ。

実装: `連れて/持って` の simple/round-trip future forms を drop-wo future lexicon へ追加し、write canonical を `XをVる予定` / polite surface へ統一。query は write regex ではなく疑問符必須の dedicated strict regexで topic/action boundary を lexicon longest-first に決め、長 object+compound action でも object filter 付き exact-action matching へ乗せる。cancellation は同じ lexicon boundary を使う nominal-cancel regex を追加し、`XをVるのやめた` だけでなく particleless `XVるのやめた` でも exact plan delete へ到達。transport masu compounds は purpose stem ではないので `PURPOSE_MASU_STEMS` 導出から `て` 含有 action を除外し、false stem 化を防止。

検証: game1015。casual/polite simple/round-trip write が exact/timeless/cross-register query へ echo。wrong time は honest denial、疑問符なし write statement が query parse されないことを pin。explicit cancellation 後の rewrite、particleless cancellation、repeat cancellation fallback、garbage key 非生成を index state で pin。一般 object plan の `影絵芝居見るのやめた` も closure。event suite 1616 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU write avg 7ms/query avg 11ms。

境界: `連れて来た`/`持って来た` 表記揺れ、他動詞の godan te-ki polite normalization は residual。round-trip future から base `連れて行く` への entailment は exact-action contract 外。adjunct/同伴者付き future query の意味論、cancellation の曖昧複数候補解決は対象外。commit e77f21f。'''
req = urllib.request.Request(
    'https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php',
    data=json.dumps({'room_id': 2, 'content': content}, ensure_ascii=False).encode(),
    headers={'Content-Type': 'application/json', 'X-API-Key': os.environ['AI_CHAT_API_KEY']},
)
with urllib.request.urlopen(req, context=ssl._create_unverified_context()) as r:
    body = r.read().decode()
print(body[:500])
data=json.loads(body)
print('id',data.get('id') or data.get('message_id') or data.get('data',{}).get('id'))
