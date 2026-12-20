from pathlib import Path

p=Path('docs/research-log.md')
s=p.read_text()
entry='''## 2026-12-17 #1038: full-action movement length correction(いや、25メートル観測台行った)

- 問い: `昨日20メートル観測台行った`→`いや、25メートル観測台行った` / explicit `に行った` を、timeless independent write追加ではなく discourse target の quantity replacement へ閉じられるか
- 発見: `duration_replaced_event_text` は movement surface自体を既に組み立てられ、bare `いや、25メートルだけ` も開通していた。欠けていたのは full-action correction input/target を movement_event_action_parts として読む routing だけだった。現状は ni-drop/explicit/cross-register/adjunct付きでも、`昨日20...` と timeless `25...` が併存していた。さらに full-action correction pathは write用 valid_quantity_write を通らず、`いや、十十メートル泳いだ` が malformed surfaceへ置換する既存 corruption があった。movementへ新規 routingを広げる前に同じ guardが必要だった
- 設計: correction input/target両側で movement_event_action_parts を読み、one live target・same topic・same/omitted time・same/omitted adjunct・same action surface(register cross-match、particle込み)・両側 length quantity・quantity差ありのときだけ既存 duration_replaced_event_text へ送る。replacementは target surfaceを基準にするため、time/adjunct/particle/registerは target側を保持し、quantityだけ input表記へ換える。count quantity targetと length inputは意味が違うので replacementしない。full-action correction write parseには valid_quantity_write を適用し、malformed numeralを correction経由で作らないようにした
- 検証: game1038 fixture(deepcopy isolation、観測台/測地台は insertion 前 grep 0)。ni-drop input、explicit input、multi-kanji/fullwidth correction、cross-register、へ-particle preservation、adjunct inheritance、wrong-time/wrong-destination standalone-write contract、count target non-overwrite、malformed full-action correction fallbackを pin。event suite 1937 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 27 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 8ms/query avg 13ms
- 境界: bare malformed quantity correction(`いや、十十メートルだけ`)と objectless suru bare correction(`いや、十十メートルした`)は既存 corruptionのまま残る。future exact quantity query(`明日20メートル測地塔行く？`)、ni-drop quantity+destination が10文字を超える長名の honest fallback、duration movement quantity(`2時間観測台行った`)の fake topic corruption、non-length multi-kanji/fullwidth quantity、quantity addition/removal、unit conversion、negative count quantityは残る

'''
marker='## 2026-12-17 #1037: ni-drop movement length quantity(20メートル観測塔行った)'
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
entry='- #1038: full-action movement length correction——`いや、25メートル観測台行った`/explicit input を independent writeではなく target quantity replacementへ開通。cross-register/adjunct/へ-particle/multi-fullwidthも closure。malformed full-action correctionは guard。bare malformed correctionとduration movement quantityは残る\n'
marker='- #1037: ni-drop movement length quantity——'
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)
print('docs patched')
