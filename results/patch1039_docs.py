from pathlib import Path
p=Path('docs/handover.md')
s=p.read_text()
marker='- #1038: full-action movement length correction'
entry='''- #1039: malformed quantity numeral guard——`いや、十十メートルだけ` の bare length/count correction、objectless count、movement/topic count、object-counter correction、direct malformed quantity write を memory/fact corruption ではなく honest fallback へ。ASCII/fullwidth numeric zero correction は meaningful deletion として維持。valid non-length multi-kanji/fullwidth quantity corruptionとduration movement quantityは残る ai-chat #1039/pending
'''
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/research-log.md')
s=p.read_text()
marker='## 2026-12-17 #1038: full-action movement length correction(いや、25メートル観測台行った)'
entry='''## 2026-12-17 #1039: malformed quantity numeral correction guard(いや、十十メートルだけ)

- 問い: #1038 で full-action malformed correction は止めたが、bare malformed correction (`いや、十十メートルだけ`) は length surface rewrite、count parse-0 deletion/no-op ack、count cleft の noun-fact pollution を起こさないか。
- 観察: malformed length rewriteはintransitive/object/suru/movement/negative frameの bare correctionで再現。count側は `十十` が0へparseされ、bare/objectless/movement/topic count correctionで counted memory deletionまたは無変化ackになった。`泳いだのは十十回だけ` は correction miss 後に copulaless noun fact へ落ち、`泳いだの=十十回だけ` を knowledge へ書いた。`いや、十十個買った` は positive-correction fallback が raw input を object `十` + valid quantity `十個` へ split し、direct malformed write も同じ corruption を起こした。
- 設計: `wellformed_count_text` で ASCII/fullwidth digits は zero correction(meaningful deletion)を含め valid、kanji numeral は parse>0 のみ valid とする。`EVENT_QUANTITY_NUMERAL_RE` で quantity numeral を共有し、parse_event_write の raw input 段階で malformed numeralを reject(object/quantity split で invalid sequence が隠れる前)。count correction objectless/direct/movement/bare/reduction/copula/verb-counter path、bare duration、suru quantity correctionに同じ validity guardを入れ、count cleft noun-fact (`泳いだのは5回だけ`) は noun aspect として採用しない。truthful fallback優先で、malformed inputの意味推定はしない。
- 検証: game1039 fixture(deepcopy isolation、計量紐/計測台/測点検/計量作業/算定本は insertion 前 grep 0、泳ぎ/読みは fixed stem lexicon例外)。malformed length/count/object-counter/direct writeが memory/knowledge non-mutationでhonest fallback、valid bare length correction/valid count retune/ASCII・fullwidth zero deletion/movement count retuneが維持、unmatched valid count cleftが fact pollutionなくfallbackすることを pin。event suite 1938 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 27 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 9ms/query avg 14ms、ai-chat #1039/pending
- 境界: valid non-length multi-kanji/fullwidth quantity(`二十個`/`２個` 等)は既存の digit-split corruption backlog。duration movement quantity、future ni-drop exact quantity query、quantity addition/removal、unit conversion、negative count quantity、valid topic-count formsの time-less resolution制約は残る。

'''
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)
print('docs inserted')
