from pathlib import Path
p=Path('docs/handover.md')
s=p.read_text()
s=s.replace('duration/count negative quantity、quantity addition/removal、unit conversion、non-length fullwidth/multi-kanji quantity corruption は残る','duration/count negative quantity、quantity addition/removal、unit conversion、pre-object/objectless counter ambiguity、duration movement quantity は残る',1)
marker='- #1039: malformed quantity numeral guard'
entry='''- #1040: valid non-length multi-kanji/fullwidth quantity——`二十個`/`２個`/`二十時間`/`２時間`/`二十杯` を digit split/fake object ではなく quantity split へ開通。bare/cross-notation queryとduration/counter correctionも closure。objectless/pre-object counter ambiguityはhonest fallback、unit conversionとduration movement quantityは残る ai-chat #1040/pending
'''
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/research-log.md')
s=p.read_text()
marker='## 2026-12-17 #1039: malformed quantity numeral correction guard(いや、十十メートルだけ)'
entry='''## 2026-12-17 #1040: valid non-length multi-kanji/fullwidth quantity(二十個/２時間)

- 問い: #1035/#1039 の残件だった valid non-length multi-kanji/fullwidth quantity (`二十個`/`２個`/`二十時間`/`２時間`) を、digit split/fake object corruptionではなく quantity semanticsへ乗せられるか。
- 発見: explicit object(`算定本を二十個買った`)は exact surface では書けていたが quantity として分解されず、bare object query は落ちていた。objectless `二十個買った` は `二` object + `十個` quantity へ split し、`２個買った` は fake object `２個` になった。intransitive `二十時間走った` は fake topic `間`、`２時間走った` は fake object `２時間` だった。core を広げるだけでは objectless counter が objectless activity へ新しく開いてしまうため、既存の pre-object counter ambiguity guard も fullwidth/multi-kanji へ揃える必要があった。duration correction は multi/fullwidth input が timeless independent write になり、counter correctionは fullwidth input が fallbackだった。
- 設計: numeric quantity core の non-length unit alternative を count coreと同じ ASCII/fullwidth digits + positional kanji numerals へ拡張した。surfaceは保持し、`quantity_notation_scope_key` で数値表記だけ正規化する（`二十個`/`２０個`/`20個` は同じ scope、unit conversionはしない）。pre-object/objectless counter ambiguity guardを同じ numeric coreへ拡張し、`二十個買った`/`２個買った`/`二十冊本を読んだ` は ASCII と同じく honest fallback に留める。duration/action/bare correction regexと object-counter correction regexを widening し、write可能になった surfaceを correctionでも replacement する。#1035 fixtureの「non-length非拡張」parse expectationは今回の意図的 coverage変更へ更新した。
- 検証: game1040 fixture(deepcopy isolation、検量珠/検査資料/検量茶は insertion 前 grep 0、泳ぎ/読みは fixed stem lexicon例外)。object counter exact/bare/cross-notation/recall、different-value fallback、multi/fullwidth counter correction、intransitive duration bare/cross/correction、explicit object duration、volume counter、objectless/pre-object counter fallbackを pin。event suite 1939 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 27 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 7ms/query avg 16ms、ai-chat #1040/pending
- 境界: unit conversion(`1メートル` vs `100センチ`)、quantity addition/removal、negative count/duration quantity、duration movement quantity(`2時間観測台行った`)、future ni-drop exact query、pre-object/objectless counter ambiguityは残る。`匹`/`口` は correction regexにあるが write quantity core未対応のまま。objectless counter writeは意味上のobjectを推定せず fallback維持。

'''
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)
print('docs inserted')
