from pathlib import Path
p=Path('docs/handover.md')
s=p.read_text()
old='''- backlog: te-ki positive exact は `買ってきた`→`買った` collapse により plain positive と区別できない。objectless non-motion te-ki(`読んできませんでした` 等)は honest fallback、activity noun/object-purpose ambiguity の closed guard 外 residual。potential は short positive achievement forms のみ closure で、negative potential/full `られる`/取れた・入れた lexical ambiguity は残る。length quantity unit は #1022 closure、positive-to-positive quantity correction は intransitive full-action+bare replacement closure、negative length quantity exact/correction は intransitive closure。object/movement/suru full-action quantity correction、duration/count negative quantity、unit conversion は残る
'''
new='''- backlog: te-ki positive exact は `買ってきた`→`買った` collapse により plain positive と区別できない。objectless non-motion te-ki(`読んできませんでした` 等)は honest fallback、activity noun/object-purpose ambiguity の closed guard 外 residual。potential は short positive achievement forms のみ closure で、negative potential/full `られる`/取れた・入れた lexical ambiguity は残る。length quantity unit は #1022 closure、positive-to-positive quantity correction は intransitive full-action+bare replacement closure、negative length quantity exact/correction は intransitive closure。object full-action quantity correction は #1026 closure、movement quantity は intransitive frame 経由で既存 closure、objectless suru full-action quantity correction、duration/count negative quantity、unit conversion は残る
- #1026: object full-action quantity correction——`昨日補修紐を2メートル買った`→`いや、3メートル買った` が independent write になる write-ack lying を closure。objectless/explicit-object input とも conservative replacement。objectless suru(`いや、3時間した`)は残件
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)

p=Path('docs/research-log.md')
s=p.read_text()
anchor='''## 2026-12-17 #1025: negative length-quantity correction(いや、50メートル泳がなかった)
'''
entry='''## 2026-12-17 #1026: object full-action quantity correction(いや、3メートル買った)

- 問い: `昨日補修紐を2メートル買った` の直後の natural correction `いや、3メートル買った` / `いや、補修紐を3メートル買った` を、timeless independent write ではなく surface replacement へ閉じられるか
- 発見: bare `いや、3メートルだけ` は #1023 で既に replacement だったが、full-action objectless form は intransitive topic `買い` として independent write され、explicit-object form は同 topic へ timeless duplicate されていた。いずれも元の dated memory が残り、新量 query へ答えられない write-ack lying だった。movement quantity(`検査場まで2時間歩いた`)は intransitive frame の adjunct として既に #1023 path で replacement でき、残る objectless suru(`いや、3時間した`)は quantity を pseudo-topic 化して独立 write する別 corruption だった
- 設計: object event target に対しても #1023 の conservative quantity replacement を使う。one live discourse target、positive past、single-date、same/omitted time、same/omitted adjunct、same action surface family、both sides replacement-supported quantity、異なる quantity のときだけ quantity slot を書き換える。objectless input は discourse target の object topic を引き継ぎ、explicit-object input は topic一致を要求する。replacement helper は既存 `duration_replaced_event_text` を reuse し、object counter/length/duration unit family を広げない。wrong action は fallback、wrong time/adjunct mismatch の supersede は既存 contract 通り未対応
- 検証: game1026 fixture(deepcopy isolation、補修用紐/結束紐/補強テープは insertion 前 grep 0)。objectless/explicit-object length correction、old query removal、adjunct inheritance/input adjunct、explicit-object counter correction(`2個`→`3個`)、wrong-action guard、parse/helper shape を pin。event suite 1925 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 8ms/query avg 18ms
- 境界: objectless suru full-action correction(`いや、3時間した`)、negative object quantity write/correction、quantity addition/removal、mismatch action/time supersede、count occurrence correction、unit conversion は残る。movement quantity correction は intransitive frame で既存 closure を fixture外 probeで確認したが新規 fixture は追加しない

'''
assert s.count(anchor)==1
s=s.replace(anchor,entry+anchor,1)
p.write_text(s)
print('docs patched')
