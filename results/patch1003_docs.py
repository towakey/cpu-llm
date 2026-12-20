from pathlib import Path
path = Path('docs/research-log.md')
text = path.read_text()
entry = '''## 2026-12-17 #1003: exact casual inverse future(彫る？/行ってくる？)

- 問い: #1002 residual の inverse casual(`彫る？`)が stem substring で polite compound memory(`彫り直します`)へ overreach する問題を、ni-drop/wo-drop query を壊さずに exact 化できるか
- 発見(negative iteration): naive に exact 化すると game632/665/675/893/975 が regression した。`ピクニック行く？` や `算盤買う？` は parse 上 object+verb に分かれず fused verb になり、旧 stem substring は accidental な boundary resolver として load-bearing だった。つまり旧挙動は overreach と必要 coverage の両方を同じ mechanism で起こしていた
- 設計: dictionary form から polite candidate を形態的に逆生成する——godan endings は deterministic、終わり `る` は ichidan/godan-ru 両候補、`Xする`/`くる/来る`、ra-row honorifics(`なさる`→`なさいます` 等)は closed irregular。照合は依然 exact stored surface のみ。fused query は事前に object boundary を決めず、memory index の topic+action composite(`算盤`+`買う予定`)と exact 比較する——#1001 の suru split composition を一般化した形。movement/recipient の exact action extraction は `を` だけでなく `に/へ` も見る。fused existence(`ミーティングある？`)は特定 action の yes/no ではなく plan existence なので従来の broad existence semantics を保存
- 検証: game1003 fixture(琥珀板/藍染布/紫草根/金継工房/白樺皮——exact-string pin で collision 回避)、`彫る？` が `彫り直します` に overfire しない、`彫り直す？`/`編む？`/`比べる？` の exact inverse、`行ってくる？`→`行ってきます`、ni-drop fused `金継工房行ってくる？`、wo-drop fused `白樺皮編む？` が canonical echo。直接 form assertions は bare hiragana `くる`→`きます` と `なさる`→`なさいます` も pin
- 検証: event suite 1604 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 12ms
- 境界: base/compound surface は exact-action contract では別 plan(`行く` と `行ってくる`、`編む` と `編み直す`)——自然言語上の entailment を推論しない限界は残る。composite は fused casual coverage のための memory-backed exact 照合だが、valid compound verb と object+action composition が文字列上完全一致する場合(例: 実在 compound `見直す` と `見`+`直す`)は原理的に区別できない。非標準 polite surface をユーザーが書いた場合は generated candidate に exact match し得る

'''
marker = '## 2026-12-17 #1002: generalized polite future(編みますか/比べますか)\n'
assert text.count(marker) == 1
path.write_text(text.replace(marker, entry + marker))

path = Path('docs/handover.md')
text = path.read_text()
old = '- #1002: generalized polite future——`編みますか`/`比べますか` 等の regular godan/ichidan terminal-か形を exact candidate surfaces で開通。inverse casual stem overreach と irregular honorific casual inverse は backlog ai-chat #1002/id914\n'
new = '- #1003: exact casual inverse future——`彫る？` の compound overreach を止め、`行ってくる？`/fused `算盤買う？` を deterministic inverse+exact topic-action composite で開通。base/compound entailment は exact-action contract 外\n- #1002: generalized polite future——`編みますか`/`比べますか` 等の regular godan/ichidan terminal-か形を exact candidate surfaces で開通 ai-chat #1002/id914\n'
assert text.count(old) == 1
path.write_text(text.replace(old, new))
print('docs patched')
