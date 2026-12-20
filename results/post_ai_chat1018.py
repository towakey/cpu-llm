import json, ssl, urllib.request, os
content = '''【実験結果 #1018】godan te-ki polite normalization(買ってきました)

問い: `買ってきました` 等の godan te-ki polite が wrong-form canonical(`買っました`)や unreachable exact memory になっている backlog を閉じられるか。

発見: ichidan/simple te(`食べてきました`)は generic `てきました→ました` で正しく畳まれるが、godan sound-change は dictionary-final consonant が te-form から一意に復元できない。`買ってきました` は `買っました` に壊れ、wo-drop では write 自体が落ちる。`読んできました` は normalize されず exact surface 保存、`泳いできました` は wo-drop で `泳い+できました` の pseudo-potential に corruption していた。casual 側も `んできた` はあったが voiced ぐ-te `泳いできた` だけ generic てきた rule から漏れていた。

実装: godan sound-change te-ki polite は morphological ambiguity を避け、正しい polite ではなく unambiguous casual past へ畳む(`買って→買った`、`読んで→読んだ`、`書いて→書いた`、`泳いで→泳いだ`、`話して→話した`)。register は失うが event polarity/time/object は保ち、existing cross-register matcher が plain polite/casual query へ橋渡しする。`行ってきました` は movement-owned round-trip なので除外、`入って/帰って/持ってきました` の既存 special case は維持。casual `いできた→いだ` を足し、exact polite query が generic `ました→た` reverse 経路でも同じ canonical へ届くようにした。

検証: game1018。explicit/wo-drop、exact/polite/casual/timeless query、ぐ-te casual exact、ichidan regression、positive→negative correction、`持って/入って/行ってきました` special/round-trip parse を pin。event suite 1619 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU write avg 7ms/query avg 13ms。

境界: te-ki negative/future(`買ってきませんでした`/`買ってきます`)は scope が異なるため対象外。come-back directional nuance は従来 contract 通り残さない。`話した？` のような object/activity noun ambiguity は別 backlog。commit 8e46dcf。'''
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
