from pathlib import Path
p=Path('docs/handover.md')
s=p.read_text()
s=s.replace('pre-object/objectless counter ambiguity、negative duration movement、future ni-drop exact quantity query は残る','pre-object/objectless counter ambiguity、negative duration movement は残る',1)
s=s.replace('unit conversionとnegative duration movement/future ni-drop exact queryは残る ai-chat #1040/id952','unit conversionとnegative duration movementは残る ai-chat #1040/id952',1)
s=s.replace('negative duration movement writeとfuture ni-drop exact quantity queryは残る ai-chat #1041/id953','negative duration movement writeは残る ai-chat #1041/id953',1)
marker='- #1041: duration movement quantity——'
entry='- #1042: future ni-drop exact quantity query——`明日2時間予測台行く？`/`行きますか？` が fallback/ false denial ではなく exact movement plan へ開通。数値表記 cross-match、length/count、explicit particle、adjunct付きも closure。bare queryは quantity-agnostic、different quantityは truthful denial。negative duration movementは残る ai-chat #1042\n'
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/research-log.md')
s=p.read_text()
marker='## 2026-12-17 #1041: duration movement quantity(2時間測時台行った)\n'
entry='''## 2026-12-17 #1042: future ni-drop exact quantity query(明日2時間予測台行く？)

- 問い: #1037/#1041 の残件だった future ni-drop exact quantity query (`明日2時間予測台行く？`) を、fallbackや false denial ではなく既存 plan memory へ届けられるか。
- 発見: write側は #1041 で `明日2時間予測台に行く予定` を bare destination topic へ正しく書けていた。しかし ASCII/fullwidth exact query は generic future yes/no parserの digit-fusion guard (`24日何する？` 防止) に巻き込まれて fallback、kanji numeral query は parse されても quantity prefix を含まない composite action (`予測台行く予定`) との比較になり false denial (`その予定は覚えていません`) だった。explicit `に` queryでも、stored surfaceと queryの数字表記が違うと action extraction が raw notation の topic markerを探して失敗した。length (`20メートル`) と count (`2回`) も同じ gap だった。
- 設計: digit-containing composite verbの guard は leading wellformed quantity + movement future verb の場合だけ通し、interrogative/date fusion guardは維持する。stored surfaceは書き換えず、future yes/no matcher内だけ `normalize_quantity_notation_text` で valid quantity numeralを ASCII decimal keyへ正規化して比較する（`二時間`/`２時間`/`2時間` は同じ、unit conversionはしない）。ni-drop composite比較では topic直前の trailing movement quantityを `movement_quantity_before_topic` で復元し、bare compositeと quantity compositeの両方を認める。これで bare queryは従来通り quantity-agnostic、exact queryは quantity必須のままになる。explicit object側は normalized object filterで quantity一致を確認した後、action extraction用にだけ leading quantityを外して bare destination markerを引く。different quantityは引き続き truthful denial。`24日何する？`/`明日2時間何する？`/`明日どこ行く？` の parse guardは fixtureで固定した。
- 検証: game1042 fixture(deepcopy isolation、予測台は insertion 前 grep 0)。ASCII/multi-kanji/fullwidth stored・query cross-match、exact/drop/explicit/polite query、adjunct付き plan、different quantity denial、bare query quantity-agnostic、length/count quantityを pin。#1041 fixtureの future exact expectationは旧 intentional fallback から今回の yes 応答へ更新。event suite 1941 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 27 false 0、reliability ALL PASSED、memory scaling 49/49。CPU latency benchmarkはhost noiseが大きく、interleaved pre/postで write は両者おおむね15-25ms、query は pre 53-87ms/post 56-89msの central rangeが重なり outliers は pre 80ms/post 122msまでばらついた。bench queries自体は変更した future yes/no pathへ入らず、target exact future queryは30回 avg 14.8ms (min 8.5/max 27.7) で regression evidenceはなかった、ai-chat #1042
- 境界: negative duration movement write/query semantics、unit conversion、quantity addition/removal、duration/count negative quantityは残る。time-less exact future queryは同じ matcher経路で開くが fixtureの主対象にはしていない。malformed `十十時間` queryは write不能なplanとして denialになりうる（意味推定はしない）。

'''
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)
print('docs updated')
