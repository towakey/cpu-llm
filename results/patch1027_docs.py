from pathlib import Path
p=Path('docs/handover.md')
s=p.read_text()
old='''object full-action quantity correction は #1026 closure、movement quantity は intransitive frame 経由で既存 closure、objectless suru full-action quantity correction、duration/count negative quantity、unit conversion は残る
- #1026: object full-action quantity correction——`昨日補修紐を2メートル買った`→`いや、3メートル買った` が independent write になる write-ack lying を closure。objectless/explicit-object input とも conservative replacement。objectless suru(`いや、3時間した`)は残件 ai-chat #1026/id938
'''
new='''object full-action quantity correction は #1026 closure、movement quantity は intransitive frame 経由で既存 closure、objectless suru full-action quantity correction は #1027 closure。duration/count negative quantity、quantity addition/removal、count occurrence correction、unit conversion は残る
- #1027: objectless suru quantity correction——`昨日確認作業を2時間した`→`いや、3時間した` を conservative replacement へ開通。standalone objectless duration+する write は pseudo-topic corruption なので honest fallback 化
- #1026: object full-action quantity correction——`昨日補修紐を2メートル買った`→`いや、3メートル買った` が independent write になる write-ack lying を closure。objectless/explicit-object input とも conservative replacement ai-chat #1026/id938
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)

p=Path('docs/research-log.md')
s=p.read_text()
anchor='''## 2026-12-17 #1026: object full-action quantity correction(いや、3メートル買った)
'''
entry='''## 2026-12-17 #1027: objectless suru quantity correction(いや、3時間した)

- 問い: `昨日確認作業を2時間した` の直後の natural correction `いや、3時間した` を、quantity pseudo-topic の independent write ではなく surface replacement へ閉じられるか
- 発見: objectless suru input は `3時間` を pseudo-topic にした独立 memory を追加し、元の dated object memory を残す write-ack lying だった。polite input(`3時間しました`)は write parse 自体がなく honest fallback。explicit-object/bare form は #1026/#1023 で既に replacement だった。さらに correction mismatch/same-quantity/no-quantity target でも standalone positive write path が pseudo-topic memory を作り、訂正失敗時ほど corruption が残る構造だった
- 設計: correction input は write coverage とは分離し、`time? adjunct? duration-quantity + した/しました` を correction専用 shape として読む。target は #1026 と同じ conservative 条件——one live discourse target、positive past object event、single-date、same/omitted time、same/omitted adjunct、same suru action family、両側 quantity、異なる quantity。replacement は target surface の quantity slot だけ変え、time/adjunct/politeness/date/count/order metadata を保つ。standalone objectless duration+する write は retrievable activity topic を持たないため guard して honest fallback にする。`3時間勉強した` のような activity 付き write は影響しない
- 検証: game1027 fixture(deepcopy isolation、配線確認/点検作業は insertion 前 grep 0)。casual/polite correction、explicit-time、adjunct inheritance/input adjunct、adjunct mismatch/wrong-time/same-quantity/no-quantity target fallback、standalone write guard、old query removal、parse/helper shape を pin。event suite 1926 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 10ms/query avg 16ms
- 境界: quantity addition/removal(`昨日泳いだ`→`いや、25メートル泳いだ`、逆方向)、count occurrence correction(`3回走った`→`5回走った`)、negative object/suru quantity、multi-date/ambiguous target、mismatch action/time supersede、unit conversion は残る。objectless duration+する の standalone write coverage は topicless semantics のため開けない

'''
assert s.count(anchor)==1
s=s.replace(anchor,entry+anchor,1)
p.write_text(s)
print('docs patched')
