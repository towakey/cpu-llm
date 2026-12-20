from pathlib import Path
p=Path('docs/handover.md')
s=p.read_text()
s=s.replace('pre-object/objectless counter ambiguity、duration movement quantity は残る','pre-object/objectless counter ambiguity、negative duration movement、future ni-drop exact quantity query は残る',1)
s=s.replace('unit conversionとduration movement quantityは残る ai-chat #1040/id952','unit conversionとnegative duration movement/future ni-drop exact queryは残る ai-chat #1040/id952',1)
marker='- #1040: valid non-length multi-kanji/fullwidth quantity——'
entry='- #1041: duration movement quantity——`2時間測時台行った`/`二十`/`２時間` を fused fake topicではなく bare destination topic+canonical `に` movementへ開通。bare/full-action correction、adjunct/へ-particle/future planも closure。negative duration movement writeとfuture ni-drop exact quantity queryは残る ai-chat #1041\n'
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/research-log.md')
s=p.read_text()
marker='## 2026-12-17 #1040: valid non-length multi-kanji/fullwidth quantity(二十個/２時間)\n'
entry='''## 2026-12-17 #1041: duration movement quantity(2時間測時台行った)

- 問い: #1040/#1037 の残件だった duration movement quantity (`2時間測時台行った`) を、fused fake topic ではなく movement quantity semanticsへ乗せられるか。
- 発見: explicit `に/へ` 付きの `昨日2時間観測台に行った` は bare destination topic へ正しく書けていたが、ni-drop `昨日2時間観測台行った` では quantity+destination が index topic (`2時間観測台`) へ融合していた。ASCII positional kanji/multi-kanji/fullwidth、future plan、adjunct付き、30分でも同じ fusion だった。bare duration correction (`いや、3時間だけ`) は explicit targetでは既存 duration replacement へ届いていたが、full-action correction (`いや、3時間観測台行った`) は length-only gate により independent write になり、fake topic `3時間観測台` を追加していた。
- 設計: ni-drop movement parserの quantity-lead extraction を occurrence count/length だけでなく duration units (`時間半/時間/分間/分半/分`) へ拡張し、quantity を canonical prefixへ残したまま index keyを bare destinationへする。movement full-action quantity correction の acceptanceを `LENGTH_QUANTITY_FULL_RE` から length+duration の `ACTION_QUANTITY_CORRECTION_FULL_RE` へ広げ、same-time/same-action/adjunct constraintは変更しない。occurrence countは既存 count semanticsと競合するためこの gate に入れず、`2回` targetの非上書きは維持する。
- 検証: game1041 fixture(deepcopy isolation、測時台/観時塔は insertion 前 grep 0)。ni-drop ASCII/multi-kanji/fullwidth write が canonical `に` surface+bare destination index、exact/explicit/bare/recall/cross-notation query、future plan bare query/recall、negative duration movement writeの honest fallback/non-mutation、ni-drop/explicit/fullwidth bare/adjunct/へ-particle correction replacement、count target非上書き、malformed `十十時間` correction/write guardを pin。event suite 1940 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 27 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 11ms、ai-chat #1041
- 境界: negative duration movement write/query semantics、future ni-drop exact quantity query (`明日2時間測時台行く？`)、unit conversion、quantity addition/removal、duration/count negative quantityは残る。count targetに対する duration full-action correctionは conservative に target replacementせず standalone write fallback semanticsのまま。destination名そのものが duration quantityで始まる rare noun は quantity優先で解釈する。

'''
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)
print('docs updated')
