from pathlib import Path

log = Path('docs/research-log.md')
text = log.read_text()
entry = '''## 2026-12-17 #1007: wo-drop purpose-form object fusion(映画見に行く)

- 問い: `明日映画見に行く` が topic `映画見` に融合し、object-purpose の自然な query から到達しない write-ack lying backlog を開通できるか
- 発見: write 側だけでなく query 側にも2つの欠落があった。future yes/no parser は verb 内の `に` を受理できず `映画を見に行く？` を parse できない。さらに retrieval の adjunct splitter は `見に行く予定` の `見に` を場所/同伴 adjunct と誤読し、bare action `行く予定` へ潰していた。round-trip polite `見に行ってきます` も generic masu→dictionary 変換では正しい `見に行ってくる` を生成できなかった
- 設計: 既存の casual object future lexicon から masu stem を導出し、movement topic の末尾と longest-first で照合——`映画見`+`に行く` を `映画を見に行く` へ canonicalize する。split は explicit `に` movement に限定し、activity/time/place noun guard(`お花見`/`お使い`/`見送り`/`家飲み`/`夏休み` 等)では従来の movement noun を維持する。query parser は同じ boundary rule を使い、retrieval では verb-internal purpose `に` を adjunct から復元して exact action equivalence へ渡す。`Vてきます`→`Vてくる` の round-trip candidate も補強
- 検証: game1007 fixture(白磁皿/黒釉皿/硯箱/藍染反物/家飲み/夏休み——exact-string pin で collision 回避)。fused/full/timeless/polite future query、casual write→polite round-trip query、polite write→casual inverse、past fused/full query が canonical echo。base action(`見る？`/plain `見に行く？`)は exact-action contract で denial。`家飲み`/`夏休み`/`お使い`/`星見` guard、interrogative guard を pin。game721 は旧来の nonsense canonical expectation(`映画見`)を truthful split 側へ更新
- 検証: event suite 1608 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 16ms
- 境界: affirmative movement frame のみで、negative purpose(`映画見に行かなかった`)は従来の unsplit boundary。stem coverage は casual object future lexicon由来なので `見直しに行く` 等の compound stem は対象外。activity noun と object-purpose は表面レベルでは不可分なため closed guard 以外の lexical false-positive/negative は残る。`Vてきる`/`Vてく` のような invalid candidate は round-trip stem では生成しないが、通常 stem の invalid candidate 問題は既存 contract

'''
marker = '## 2026-12-17 #1006: excess-form plain entailment(飲みすぎた→飲んだ？)\n'
assert text.count(marker) == 1
text = text.replace(marker, entry + marker, 1)
log.write_text(text)

hand = Path('docs/handover.md')
text = hand.read_text()
old = '- backlog: wo-drop purpose-form object fusion——`明日映画見に行く` は topic `映画見` に融合し query 到達不能(write-ack lying)。`を` 版は開通済みで object boundary 検出(verb stem lexicon との longest match)が必要な design 級。`映画ばかり見た` の topic 融合も同種 marginal。potential past(`見れた`/`泳げた`)は honest-None coverage\n'
new = '- backlog: negative purpose-form(`映画見に行かなかった`)は unsplit のまま。`映画ばかり見た` の topic 融合も同種 marginal。activity noun/object-purpose ambiguity の closed guard 外 residual と potential past(`見れた`/`泳げた`)honest-None coverage は残る\n- #1007: wo-drop purpose-form object fusion——`明日映画見に行く` を object+目的形へ split し `映画を見に行く予定` として future/past yes/no 到達。time/place-activity guard と round-trip `てきます` inverse も補強\n'
assert text.count(old) == 1
text = text.replace(old, new, 1)
hand.write_text(text)
print('docs patched')
