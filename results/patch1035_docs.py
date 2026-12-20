from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
anchor='''## 2026-12-17 #1034: fullwidth occurrence count(２回走った)
'''
entry='''## 2026-12-17 #1035: multi-kanji/fullwidth length quantity(二十メートル泳いだ)

- 問い: `二十メートル泳いだ`/`２０メートル泳いだ` の length quantity を、`二を十メートル泳いだ` の digit split や fake object ではなく既存 length quantity lifecycle へ閉じられるか
- 発見: numeric quantity core の漢数字が1文字だけで fullwidth digit も外れていたため、leading intransitive は先頭 digit object 化、negative も同じ corruption だった。object-first(`補修紐を二十メートル買った`)は surface exact/recall には届くが、quantity として分解されず correction は independent timeless write になっていた。正しい quantity split へ載せると、positive exact/bare/recall、negative exact scope、positive/negative correction、polarity inverse は既存 #1022-#1026 lifecycle でほぼ閉じた。一方で broad length alternative を narrow all-unit alternative より先へ置くと `20キログラム` を `20キロ`+`グラム` にpartial split する regress があり、alternation順が必要だった
- 設計: count用に導入した positional kanji numeral parserを length scope keyでも reuse し、length unit に限って multi-kanji/fullwidth/mixed digit を quantity coreへ追加した。`20メートル`/`二十メートル`/`２０メートル` は surfaceを保ったまま scope keyでは同じ `20m` になり、unit alias(`キロ`/`キロメートル`/`km`)も従来通り正規化する。duration/object-counter correction regexは length alternativeだけ広げ、`二十時間`/`二十個` の unsupported write surfaceを correction経由で作らないよう narrow維持に戻した。`十十メートル` の malformed numeralは positive/negative/future writeとも honest fallback。ASCII zero length は既存contract維持で今回は変えない
- 検証: game1035 fixture(deepcopy isolation、測距紐/測量塔は insertion 前 grep 0)。intransitive write/exact/ASCII-cross exact/bare/recall、full-width/width-mixed correction、bare quantity correction、explicit-object write/correction、explicit-particle movement、negative exact scope/cross notation、negative quantity correction、polarity inverse correction、malformed positive/negative/future guard、`20キログラム` ordering guard、duration/counter non-expansion guardを pin。event suite 1934 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 27 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 7ms/query avg 12ms
- 境界: non-length multi-kanji/fullwidth quantity(`二十時間`/`二十個`/`２時間`/`２個`)は残る。objectless suru length(`二十メートル確認した`、ASCII `20メートル確認した` も同様)と ni-drop movement length(`二十メートル測量塔行った`)の corruption は既存ASCIIと同じ backlog。unit conversion(`1メートル` vs `100センチ`)、quantity addition/removal、negative count quantity、`一万万` 型の複合万表記は残る

'''
assert s.count(anchor)==1
s=s.replace(anchor,entry+anchor,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
old='''- backlog: te-ki positive exact は `買ってきた`→`買った` collapse により plain positive と区別できない。objectless non-motion te-ki(`読んできませんでした` 等)は honest fallback、activity noun/object-purpose ambiguity の closed guard 外 residual。potential は short positive achievement forms のみ closure で、negative potential/full `られる`/取れた・入れた lexical ambiguity は残る。length quantity unit は #1022 closure、positive-to-positive quantity correction は intransitive full-action+bare replacement closure、negative length quantity exact/correction は intransitive closure。object full-action quantity correction は #1026 closure、movement quantity は intransitive frame 経由で既存 closure、objectless suru full-action quantity correction は #1027 closure、full-action occurrence-count correction は #1028 closure、count-first dual-suru corruption は #1029 closure、objectless count+する/やった correction/standalone corruption は #1030-#1031 closure、time/adjunct付き objectless count correction は #1032 closure、multi-kanji count は #1033 closure、fullwidth occurrence count は #1034 closure。duration/count negative quantity、quantity addition/removal、unit conversion、fullwidth non-count quantity、non-count multi-kanji quantity corruption は残る
'''
new='''- backlog: te-ki positive exact は `買ってきた`→`買った` collapse により plain positive と区別できない。objectless non-motion te-ki(`読んできませんでした` 等)は honest fallback、activity noun/object-purpose ambiguity の closed guard 外 residual。potential は short positive achievement forms のみ closure で、negative potential/full `られる`/取れた・入れた lexical ambiguity は残る。length quantity unit は #1022 closure、positive-to-positive quantity correction は intransitive full-action+bare replacement closure、negative length quantity exact/correction は intransitive closure。object full-action quantity correction は #1026 closure、movement quantity は intransitive frame 経由で既存 closure、objectless suru full-action quantity correction は #1027 closure、full-action occurrence-count correction は #1028 closure、count-first dual-suru corruption は #1029 closure、objectless count+する/やった correction/standalone corruption は #1030-#1031 closure、time/adjunct付き objectless count correction は #1032 closure、multi-kanji count は #1033 closure、fullwidth occurrence count は #1034 closure、multi-kanji/fullwidth length quantity は #1035 closure。duration/count negative quantity、quantity addition/removal、unit conversion、non-length fullwidth/multi-kanji quantity corruption は残る
'''
assert s.count(old)==1
s=s.replace(old,new,1)
anchor='''- #1034: fullwidth occurrence count——'''
entry='''- #1035: multi-kanji/fullwidth length quantity——`二十メートル泳いだ`/`２０メートル泳いだ` を digit split/fake object ではなく length quantity memory へ開通。数値表記 cross-match、positive/negative correction、object/movement lifecycle も closure。non-length quantity、objectless suru length、ni-drop movement length corruption は残る
'''
assert s.count(anchor)==1
s=s.replace(anchor,entry+anchor,1)
p.write_text(s)
print('docs patched')
