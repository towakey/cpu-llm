from pathlib import Path
p=Path('docs/handover.md')
s=p.read_text()
old='''- backlog: te-ki positive exact は `買ってきた`→`買った` collapse により plain positive と区別できない。objectless non-motion te-ki(`読んできませんでした` 等)は honest fallback、activity noun/object-purpose ambiguity の closed guard 外 residual。potential は short positive achievement forms のみ closure で、negative potential/full `られる`/取れた・入れた lexical ambiguity は残る。length quantity unit は #1022 closure、positive-to-positive quantity correction は intransitive full-action+bare replacement closure。negative quantity wrong-key corruption と object/movement/suru full-action quantity correction は残る
- #1023: positive-to-positive quantity correction——`いや、50メートル泳いだ`/`いや、50メートルだけ` が timeless duplicate ではなく surface replacement へ開通。negative quantity corruption は残件 ai-chat #1023/id935
'''
new='''- backlog: te-ki positive exact は `買ってきた`→`買った` collapse により plain positive と区別できない。objectless non-motion te-ki(`読んできませんでした` 等)は honest fallback、activity noun/object-purpose ambiguity の closed guard 外 residual。potential は short positive achievement forms のみ closure で、negative potential/full `られる`/取れた・入れた lexical ambiguity は残る。length quantity unit は #1022 closure、positive-to-positive quantity correction は intransitive full-action+bare replacement closure、negative length quantity は intransitive exact-scope closure。object/movement/suru full-action quantity correction、duration/count negative quantity、negative quantity correction、unit conversion は残る
- #1024: negative length-quantity exact scope——`昨日25メートル泳がなかった` の wrong-key/fake-object corruption を closure。bare/別量 query へは広げず、同量 positive/negative query だけ exact evidence に使う。duration/count negative quantity は残件
- #1023: positive-to-positive quantity correction——`いや、50メートル泳いだ`/`いや、50メートルだけ` が timeless duplicate ではなく surface replacement へ開通 ai-chat #1023/id935
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)

p=Path('docs/research-log.md')
s=p.read_text()
anchor='''## 2026-12-17 #1023: positive-to-positive quantity correction(いや、50メートル泳いだ)
'''
entry='''## 2026-12-17 #1024: negative length-quantity exact scope(25メートル泳がなかった)

- 問い: `昨日25メートル泳がなかった` が wrong key `25メートル泳` / fake object `2キロを走らなかった` に write-ack lying する corruption を、negative scope を誤拡大せず閉じられるか
- 発見: negative intransitive parser は quantity を全面的に reject していたが、reject 後も broad frames が surface を拾っていた。`泳が` は existence-negative が verb fragment を noun と誤認し、`走ら` は drop-wo negative surrogate が length quantity を object と誤認した。単に matcher 側で quantity strip すると `25メートル泳がなかった`(25m未達)を bare `泳がなかった`(全く泳がなかった)へ誤拡大する。実装中には degree adjunct `とても疲れて` が quantity splitter 上は quantity に見えるため narrow guard へ混入する regression を event suite が捉え、length unit 限定へ修正した
- 設計: intransitive negative の length quantity に限定し、exact surface を verb-stem topic へ保存する。`25メートル泳がなかった` は exact claim であり、bare/別量 negative/positive query には使わない。同量 positive/negative query では contradiction/evidence として stored exact surface を echo する。`m/メートル`,`km/キロ` 等は notation variant として scope key だけ normalize し、`100cm=1m` の conversion はしない。existence-negative guard を quantity+ぐ-stem と companion/place 融合へ広げ、drop-wo/object steal より先に negative intransitive へ届ける。duration/count negative と negative potential は従来通り honest fallback。明示 correction は user retraction として positive replacement へ既存 lifecycle を使う
- 検証: game1024 fixture(deepcopy isolation)。`25メートル泳がなかった` exact/polite/timeless/wrong-time/unit notation、base/mismatch positive/negative fallback、same-quantity positive contradiction echo、same-quantity positive correction lifecycle、`2キロ走らなかった` fake-object regression、companion exact/adjunct-missing guard、duration/potential fallback、parse/index shape を pin。event suite 1625 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 10ms/query avg 15ms
- 境界: duration/count negative(`3分間/2回泳がなかった`)、negative potential、object/movement/suru negative quantity、negative quantity correction(`いや、50メートル泳がなかった`)、unit conversion は残る。quantity negative は exact surface memory で、bare activity 否定への entailment は入れない

'''
assert s.count(anchor)==1
s=s.replace(anchor,entry+anchor,1)
p.write_text(s)
print('docs patched')
