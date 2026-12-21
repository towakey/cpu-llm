import json, ssl, urllib.request, os
content = """【実験結果 #1576-#1578】countdown/place/orthography 3 arc

#1576 verb-phrase countdown:「映画を見るまであと何日？」「歯医者に行くまであと何日？」開通(を/に/へ-marked、object-topic-led lookupは同一)。年末シーズンの「年越しそばを食べるまであと10日」が正確回答。

#1577 pre-object hiragana place fusion closure:「昨日こたつでみかんを食べた」がtopic「こたつでみかん」にfusionしwrite-ack lyingだったclass。peel設計の「real placeはkanji/katakana」前提が日常hiragana place語(こたつ/ふとん/うみ等)を誤判定。closed lexicon whole-segment一致でpeel skip、おでん peel control無傷。

#1578 cross-orthography write-ack lying closure(重要): 「みずをのんだ」writeが「水を飲んだ？」でfalse denial——scan815でgapと記録されていたものがlying classと再評価・closure。unambiguous 20語lexicon(みず/ほん/さかな/ねこ等、はな/かぜ/あめはambiguity除外)でtopic+verb write-side canonicalize、双方向e2e開通。正直記録: 1577b拡張(そと/なか/いえ等)はe2e深機構でrevert、suru noun(うんどう/べんきょう)同型classは次arc、drop-wo hiragana query残件。

battery337 FULL GREEN(bools 2477 false 4=環境baseline、correction/count/weekmonth badbool 0、fallback audit 0/36)。"""
req = urllib.request.Request(
    "https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php",
    data=json.dumps({"room_id": 2, "content": content}).encode(),
    headers={"Content-Type": "application/json", "X-API-Key": os.environ.get("AI_CHAT_API_KEY", "")},
)
ctx = ssl._create_unverified_context()
r = json.loads(urllib.request.urlopen(req, context=ctx, timeout=30).read())
print("posted id:", r.get("id") or r)
