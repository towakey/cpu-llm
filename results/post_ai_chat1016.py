import json, ssl, urllib.request, os
content = '''【実験結果 #1016】transport 来 orthographic variants(連れて来た/持って来る)

問い: `連れて来た`/`持って来た` の漢字表記が、既存ひらがな auxiliary surface(`連れてきた`/`持ってくる`)と別 memory として分かれ、wo-drop では write 自体が落ちる表記揺れを閉じられるか。

発見: explicit `を` 付き past は generic object parser が漢字 surface のまま保存するため write-ack はあるが、ひらがな query と canonical が一致しない分断 memory だった。wo-drop positive/negative/future は lexicon 未登録で honest-None。漢字 `来` は negative/future で stem が変わる(`来なかった→こなかった`、`来る→くる`)ため単純文字置換では不正。さらに future yes/no parser は normalize_event_text を通らないので、write が正規化されていても orthographic query 側だけ generic fused parse へ落ちる gap があった。

実装: transport compound 限定の orthography normalizer を追加し、`連れて/持って(+行って)+来` の ending ごとに正しいくる系 surface へ写す(`来た→きた`、`来ました→きました`、`来なかった→こなかった`、`来ませんでした→きませんでした`、`来る→くる`、`来ます→きます`)。normalize は positive te-ki collapse より前に置くため、simple te-come positive は既存 contract 通り core `連れた/持った` へ畳み、round-trip `行って来た` は exact round-trip を保つ。future yes/no parser でも同じ narrow normalizer だけを適用し、full normalization の副作用は入れない。

検証: game1016。simple/round-trip positive、negative、polite negative、future、cross-orthographic exact/timeless/polite query が canonical echo。`持って来ました` は core `持ちました`、round-trip correction `いや、連れて行って来なかった` は standard negative canonical、future orthographic cancellation `行って来るのやめた` は exact plan delete を pin。event suite 1617 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU write avg 6ms/query avg 11ms。

境界: standalone movement `行って来た` と一般 object verb の `買って来た` 系は対象外。simple positive te-come が core event へ畳まれるのは既存 contract で、directional nuance は残さない。`連れて来たい` 等の desire/complex form は orthography normalize されても parser coverage は従来通り。commit 3f5ff76。'''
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
