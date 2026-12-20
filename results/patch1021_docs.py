from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='## 2026-12-17 #1020: intransitive manner te-ki scope(泳いでこなかった/泳いでくる)\n'
entry='''## 2026-12-17 #1021: short potential positive write coverage(見れた/泳げた)

- 問い: #533 で potential positive query matching は採用済みなのに、日常 register の write(`映画見れた`/`泳げた`)が honest-None のまま残る非対称を、passive/ spontaneous ambiguity を増やさず閉じられるか
- 発見: explicit `昨日映画を見れた` は broad object frameで既に write でき、plain `見た？` query も既存 `potential_base_action` で reach できた。欠けていたのは wo-drop object(`映画見れた`)と objectless/activity(`泳げた`/`走れた`)の write surface。full `見られた/食べられた` は passive reading、`取れた` は spontaneous/intransitive reading、`入れた` は plain transitive と衝突するため broad potential coverage は unsafe。`25メートル泳げた` は `メートル/m` が quantity lexicon 未登録という別 gap で落ちた
- 設計: ら抜き/godan-e short potential positive に限定して write lexicon を拡張する。object-capable verbs(見/買/食べ/飲/読/書/作/聞/聴/送)は wo-drop object frame、objectless activities(それら+寝/泳/走/遊/話)は intransitive frame に登録し、stored surface は potential form のまま exact echo する。plain query reach は central matcher の existing `potential_base_action` に任せ、parser では plain form へ書き換えない。negative potential は polarity scope が別問題なので、drop-wo negative surrogate の自動導出を explicit gate で止め、`見れなかった/泳げなかった` は honest fallback のままにする。`取れた/入れた` と full `られる` forms は exclusion
- 検証: game1021 fixture(天体写真/観察記録——insertion 前 grep 0)。wo-drop object exact/cross-register/plain/timeless/wrong-time/correction lifecycle、`書けた` object、泳ぎ objectless exact/cross-register/plain/negative no-write/correction lifecycle、`3キロ泳げた` quantity leniency、polite `走れました` cross-register/plain query、negative potential no-write/no-state を pin。event suite 1622 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 7ms/query avg 12ms
- 境界: negative potential、full `られる` potential/passive ambiguity、`取れた/入れた` lexical ambiguity、movement potential without destination は未開通。`m/メートル` quantity unit は別 backlog。positive `見れた` の ability-state vs episodic-achievement ambiguity は #533 の design commitment に従い episodic echo する

'''
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)
p=Path('docs/handover.md')
s=p.read_text()
old='- backlog: te-ki positive exact は `買ってきた`→`買った` collapse により plain positive と区別できない。objectless non-motion te-ki(`読んできませんでした` 等)は honest fallback、activity noun/object-purpose ambiguity の closed guard 外 residual、potential past(`見れた`/`泳げた`)honest-None coverage は残る\n'
new='- backlog: te-ki positive exact は `買ってきた`→`買った` collapse により plain positive と区別できない。objectless non-motion te-ki(`読んできませんでした` 等)は honest fallback、activity noun/object-purpose ambiguity の closed guard 外 residual。potential は short positive achievement forms のみ closure で、negative potential/full `られる`/取れた・入れた lexical ambiguity/`m・メートル` quantity unit は残る\n'
assert s.count(old)==1
s=s.replace(old,new,1)
old='- #1020: intransitive manner te-ki scope——`泳いでこなかった`/`明日泳いでくる` を exact compound として closure。bare compound negative の `きませんで`/`読を読んで…` corruption も honest fallback 化 ai-chat #1020/id932\n'
new='''- #1021: short potential positive write coverage——`映画見れた`/`泳げた` を exact potential surface のまま write/query開通。negative potential/full られる ambiguity は honest fallback 維持
''' + old
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('docs patched')
