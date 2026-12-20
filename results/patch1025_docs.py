from pathlib import Path
p=Path('docs/handover.md')
s=p.read_text()
old='''- backlog: te-ki positive exact は `買ってきた`→`買った` collapse により plain positive と区別できない。objectless non-motion te-ki(`読んできませんでした` 等)は honest fallback、activity noun/object-purpose ambiguity の closed guard 外 residual。potential は short positive achievement forms のみ closure で、negative potential/full `られる`/取れた・入れた lexical ambiguity は残る。length quantity unit は #1022 closure、positive-to-positive quantity correction は intransitive full-action+bare replacement closure、negative length quantity は intransitive exact-scope closure。object/movement/suru full-action quantity correction、duration/count negative quantity、negative quantity correction、unit conversion は残る
- #1024: negative length-quantity exact scope——`昨日25メートル泳がなかった` の wrong-key/fake-object corruption を closure。bare/別量 query へは広げず、同量 positive/negative query だけ exact evidence に使う。duration/count negative quantity は残件 ai-chat #1024/id936
'''
new='''- backlog: te-ki positive exact は `買ってきた`→`買った` collapse により plain positive と区別できない。objectless non-motion te-ki(`読んできませんでした` 等)は honest fallback、activity noun/object-purpose ambiguity の closed guard 外 residual。potential は short positive achievement forms のみ closure で、negative potential/full `られる`/取れた・入れた lexical ambiguity は残る。length quantity unit は #1022 closure、positive-to-positive quantity correction は intransitive full-action+bare replacement closure、negative length quantity exact/correction は intransitive closure。object/movement/suru full-action quantity correction、duration/count negative quantity、unit conversion は残る
- #1025: negative length-quantity correction——`いや、50メートル泳がなかった`/`いや、50メートルだけ` が exact negative surface replacement へ開通。polarity+quantity simultaneous correction も replacement。duration/count negative quantity は残件
- #1024: negative length-quantity exact scope——`昨日25メートル泳がなかった` の wrong-key/fake-object corruption を closure。bare/別量 query へは広げず、同量 positive/negative query だけ exact evidence に使う ai-chat #1024/id936
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)

p=Path('docs/research-log.md')
s=p.read_text()
anchor='''## 2026-12-17 #1024: negative length-quantity exact scope(25メートル泳がなかった)
'''
entry='''## 2026-12-17 #1025: negative length-quantity correction(いや、50メートル泳がなかった)

- 問い: #1024 で exact memory 化した negative length quantity の natural correction(`いや、50メートル泳がなかった`/`いや、50メートルだけ`)を、timeless duplicate や stale memory なしに replacement へ閉じられるか
- 発見: full negative correction は timeless negative write が closed なので parse できず honest fallback、bare correction は negative target を明示除外していた。さらに polarity+quantity simultaneous correction(`昨日25メートル泳がなかった`→`いや、50メートル泳いだ`)は ack しながら timeless positive を追加し、元の negative を残す write-ack lying だった。逆方向(positive→negative quantity mismatch)は honest fallbackだった
- 設計: correction context では time-less negative input を target-date inheritance 専用の synthetic probe で structural parse する。timeless negative write coverage 自体は広げない。one live discourse target、same topic、same action family、same/omitted time、same/omitted adjunct、single-date target、both sides length quantity のときだけ quantity slot を replacement し、target の time/adjunct/date/count/order metadata を保つ。bare length correction も同じ target 条件で surface replacement にする。explicit `いや` は user retraction なので、polarity と quantity が同時に変わる positive↔negative correction も同じ conservative 条件で whole-surface replacement にする。same-quantity negative-negative no-op、wrong action/time/adjunct、duration/count input は fallback
- 検証: game1025 fixture(deepcopy isolation)。full/bare negative-negative correction、old query removal、adjunct inheritance/mismatch guard、wrong action/time/duration/same-quantity guard、negative→positive と positive→negative の polarity+quantity replacement、m/unit notation、helper shape を pin。event suite 1626 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU repeat write avg 6ms/query avg 12ms(初回 query noise 25ms)
- 境界: duration/count negative write/correction、negative potential、object/movement/suru negative quantity、quantity addition/removal、mismatch action/time supersede、multi-date/ambiguous target、unit conversion は残る。negative quantity memory の narrow scope(#1024)は変更しない

'''
assert s.count(anchor)==1
s=s.replace(anchor,entry+anchor,1)
p.write_text(s)
print('docs patched')
