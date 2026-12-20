from pathlib import Path
p=Path('docs/handover.md')
s=p.read_text()
old='''- backlog: te-ki negative/future(`買ってきませんでした`/`買ってきます`)の scope/normalization は残る。activity noun/object-purpose ambiguity の closed guard 外 residual と potential past(`見れた`/`泳げた`)honest-None coverage は残る
'''
new='''- backlog: te-ki positive exact は `買ってきた`→`買った` collapse により plain positive と区別できない。`泳いで` 系 te-ki negative/future、activity noun/object-purpose ambiguity の closed guard 外 residual、potential past(`見れた`/`泳げた`)honest-None coverage は残る
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''- #1018: godan te-ki polite normalization——`買って/読んで/書いて/泳いで+きました` を casual core past へ closure。wo-drop/cross-register/correction と casual `泳いできた` も pin ai-chat #1018/id930
'''
new='''- #1019: te-ki negative/future scope——`買ってきませんでした`/`読んでくる` を exact compound として closure。plain positive/negative への scope overreach を止め、correction/cancellation は開通 ai-chat #1019/idXXX
- #1018: godan te-ki polite normalization——`買って/読んで/書いて/泳いで+きました` を casual core past へ closure。wo-drop/cross-register/correction と casual `泳いできた` も pin ai-chat #1018/id930
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)

p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-17 #1018: godan te-ki polite normalization(買ってきました)
'''
entry='''## 2026-12-17 #1019: te-ki negative/future scope(買ってきませんでした/読んでくる)

- 問い: #1018 で positive te-ki を core past へ畳んだ残件として、negative/future の compound surface を write-ack lying なく扱えるか
- 発見: explicit negative は generic object frame で exact surface 保存できたが、wo-drop negative は honest-None。さらに plain positive query(`買った？`)が `買ってきませんでした` を contradiction evidence として echo していたが、`買ってきませんでした` は exact compound negationであって plain `買わなかった` ではない。future も explicit は exact 保存できる一方 wo-drop は落ち、`読んでくる` 系は `で` が adjunct splitter に食われて stored plan に exact query が届かなかった。polite/casual cross-register も `買って` 系だけで `読んで/泳いで` 系が欠けていた
- 設計: negative は closed te-stem lexicon(EVENT_DROP_WO_TENEG_TE)に対応する core validated pair から compound negative action を derive し、surface は exact `買ってきませんでした`/`買ってこなかった` のまま保存する。positive surrogate は structural reparse 専用で semantic collapse ではない。positive query path では general object te-ki negative を plain positive contradiction から外し、base positive/negative は honest-None にする。明示 correction(`いや、買った`)はユーザーによる撤回なので positive core event へ置き換える。無印の polarity conflict auto-resolution では exact compound negative と plain positive を共存させる。future は core object verb の closed te-stemへ `てきます/てくる` を追加し exact errand plan として保存、plain future query とは分ける。voiced te-form(`んで/いで`)について、negative splitter・future object extraction・polite/casual cross-register変換を治した
- 検証: game1019 fixture(保存瓶/漢和辞典/伝票/雑穀米/昆虫図鑑——insertion 前 grep 0)。wo-drop negative exact/cross-register/timeless/wrong-time、base positive/negative fallback、positive correction lifecycle、plain positive との strict coexistence、future exact/cross-register/timeless/wrong-time/base guard、cancellation/repeat cancellationを pin。event suite 1620 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 10ms
- 境界: plain `買う/買います` への future entailment は入れない。positive exact `買ってきた？` は #1018 の collapse で plain `買った？` と区別できない。`泳いで` は closed te-stem lexicon外なので te-ki negative/future coverage 対象外。negative surface が示す compound scope 自体の意味分解はしない

'''
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)
print('docs patched')
