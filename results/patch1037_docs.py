from pathlib import Path

p=Path('docs/research-log.md')
s=p.read_text()
entry='''## 2026-12-17 #1037: ni-drop movement length quantity(20メートル観測塔行った)

- 問い: `20メートル観測塔行った` の ni-drop movement length quantity を、fake topic `20メートル観測塔` ではなく explicit-particle movement と同じ destination topic へ閉じられるか
- 発見: ni-drop movement には count/degree extraction( `3回ジム行った`→`ジム` )が既にあったが、length unit は対象外だった。positive/future は quantity+destination が fused topic として index され、canonical surface も `に` 補完後ながら topic retrieval が嘘化していた。dated negative は quantity込み surfaceが canonical で action topic `行き` から retrieve できており、timeless negative は従来通り honest fallbackだった。bare correction(`いや、25メートルだけ`)は write が正しく destination topic へ乗れば既存 movement quantity correction lifecycle に入った
- 設計: ni-drop extraction regexへ length unit(`メートル`/`キロ`系、`センチ`系、`ミリ`系、ASCII alias)を追加しただけの最小修正。positive/future は quantity prefixを canonical surfaceへ保持し、index keyは bare destinationにする。surface normalizationはせず、ASCII/multi-kanji/fullwidth surfaceは保持する。negative pathは変えない。movement文脈では `キロ` を距離単位として読む既存length quantity contractに寄せる
- 検証: game1037 fixture(deepcopy isolation、観測塔/測地塔は insertion 前 grep 0)。positive write/drop exact/explicit exact/bare drop/recall、multi-kanji/fullwidth notation cross exact、 bare quantity correction、future write/bare query/recall、dated negative exact scope、timeless negative fallback、malformed numeral guard、parser shapeを pin。event suite 1936 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 27 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 17ms
- 境界: full-action movement correction(`いや、25メートル観測塔行った`/explicit `に行った`)は target replacementではなく valid standalone writeになりうる既存contractで残る。future exact quantity query(`明日20メートル測地塔行く？`)は ni-drop countでも同じ pre-existing query gap。bare negative query(`昨日観測塔行かなかった？`)は quantity exact-scope contractで fallback。non-length multi-kanji/fullwidth quantity、quantity addition/removal、unit conversion、negative count quantityは残る

'''
marker='## 2026-12-17 #1036: objectless suru length quantity(20メートル確認した)'
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
entry='- #1037: ni-drop movement length quantity——`20メートル観測塔行った`/`二十`/`２０` を fused fake topicではなく bare destination topic+canonical `に` movementへ開通。bare correctionとfuture write/queryも closure。full-action movement correctionと future exact quantity query は残る\n'
marker='- #1036: objectless suru length quantity——'
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)
print('docs patched')
