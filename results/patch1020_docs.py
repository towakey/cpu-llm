from pathlib import Path
p=Path('docs/handover.md')
s=p.read_text()
old='''- backlog: te-ki positive exact は `買ってきた`→`買った` collapse により plain positive と区別できない。`泳いで` 系 te-ki negative/future、activity noun/object-purpose ambiguity の closed guard 外 residual、potential past(`見れた`/`泳げた`)honest-None coverage は残る
'''
new='''- backlog: te-ki positive exact は `買ってきた`→`買った` collapse により plain positive と区別できない。objectless non-motion te-ki(`読んできませんでした` 等)は honest fallback、activity noun/object-purpose ambiguity の closed guard 外 residual、potential past(`見れた`/`泳げた`)honest-None coverage は残る
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''- #1019: te-ki negative/future scope——`買ってきませんでした`/`読んでくる` を exact compound として closure。plain positive/negative への scope overreach を止め、correction/cancellation は開通 ai-chat #1019/id931
'''
new='''- #1020: intransitive manner te-ki scope——`泳いでこなかった`/`明日泳いでくる` を exact compound として closure。bare compound negative の `きませんで`/`読を読んで…` corruption も honest fallback 化 ai-chat #1020/idXXX
- #1019: te-ki negative/future scope——`買ってきませんでした`/`読んでくる` を exact compound として closure。plain positive/negative への scope overreach を止め、correction/cancellation は開通 ai-chat #1019/id931
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)

p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-17 #1019: te-ki negative/future scope(買ってきませんでした/読んでくる)
'''
entry='''## 2026-12-17 #1020: intransitive manner te-ki scope(泳いでこなかった/泳いでくる)

- 問い: #1019 境界に残した `泳いで` 系 te-ki negative/future を、object te-ki と同じ exact-scope contract で objectless activity に拡張できるか
- 発見: `泳いでこなかった`/`明日泳いでくる` は write が全落ちしていた。さらに深刻な副作用として、unsupported polite negative `泳いできませんでした`/`遊んできませんでした` が objectless suru frame で place `泳いで`+topic `きませんで`+action `した` に split され、nonsense key `きませんで` に verbatim surface を書いていた。`読んできませんでした` は negative drop-wo surrogate が bare compound verb を object `読`+`みました` に steal し、`昨日読を読んできませんでした` という corruption canonical を書いていた。どちらも write-ack lying class
- 設計: motion manner の closed triad(走って/歩いて/泳いで)だけ exact compound negative/future に追加。negative polarity mapの positive side は write-frame reparse surrogate に限定し、plain activity positive query からは contradiction evidence として使わない。明示 correction はユーザー撤回として開通、無印 polarity conflict auto-resolution では positive core activity と coexist。future は exact compound surface として登録し、plain `泳ぐ/走る` query とは分ける。cancellation nominal は object movement と同じ bare `の` を intransitive でも受理。unsupported objectless non-motion negative について、negative drop-wo surrogate の bare compound steal(`読`+`みました`)と suru negative-fragment steal(`きませんで`+`した`)を reject し honest fallback にする
- 検証: game1020 fixture(deepcopy isolation)。泳ぎ negative exact/cross-register/base guard/wrong-time/correction lifecycle、走り polite negative、歩き positive coexistence、future exact/cross-register/base guard/wrong-time/cancellation/repeat cancellation、`読んできませんでした` no-write corruption pin。event suite 1621 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 7ms/query avg 12ms
- 境界: `読んできませんでした` 等の objectless non-motion te-ki negative は exact semantics 未設計で honest fallback。positive exact `泳いできた？` は #1018 collapse で plain `泳いだ？` と区別できない。motion manner は走って/歩いて/泳いで の closed triadのみ

'''
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)
print('docs patched')
