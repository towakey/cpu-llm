from pathlib import Path

log = Path('docs/research-log.md')
text = log.read_text()
entry = '''## 2026-12-17 #1008: negative purpose-form movement(映画見に行かなかった)

- 問い: #1007 residual の negative fused purpose——`昨日映画見に行かなかった` が affirmative と違って topic `映画見` のまま残り、explicit object query と canonical が揃わない問題を閉じられるか
- 発見: negative query は probe を write frame へ再 parse する設計だったため、negative movement write 側を split すれば query 側も同じ canonical へ自動的に揃った。ただし lifecycle probe で latent corruption も見つかった——object action splitter が purpose `見に` を adjunct 扱いするため、bare correction `いや、行った` が ungrammatical `Xを行った` を作り、full correction `いや、見に行った` は particle guard で correction と認識されず objectless `見に行った` の新規 write へ落ちて negative memory が残っていた
- 設計: negative movement write にも #1007 と同じ stem lexicon/activity guard を適用し、`映画を見に行かなかった` canonical へ揃える。correction では object adjunct の末尾が purpose stem+`に` で action が movement past/negative の場合だけ、その prefix を inverse action へ保存する。full purpose correction(`見に行った`/`見に行かなかった`)は closed shape として particle guard の例外にし、matching では重複する purpose prefix を剥がして tail verb を比較する
- 検証: game1008 fixture(砕氷船/製氷皿/立ち飲み/磨刀石/金箔紙/漆塗椀/紫檀箱——exact-string pin で collision 回避)。casual/polite write が fused/full/timeless/cross-register query へ echo、wrong time/action/base action は honest fallback、positive query への negative contradiction echo は既存 semantics を維持。`立ち飲み` lexical guard、correction `いや、行った`/`いや、行かなかった` と full `いや、見に行った`/`いや、見に行かなかった` が ungrammatical `を行った` を作らず polarity replacement することを pin
- 検証: event suite 1609 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 11ms/query avg 19ms
- 境界: fused negative round-trip(`映画見に行ってこなかった`)は write coverage 自体がまだ honest-None(explicit `を` 版は generic negative object frame で受理)。compound stem、closed guard 外の activity ambiguity、external adjunct 付き correction は対象外。correction の bare tail `行った` は文脈上の polarity inverse として purpose を保存するが、目的を変える correction を推論するわけではない

'''
marker = '## 2026-12-17 #1007: wo-drop purpose-form object fusion(映画見に行く)\n'
assert text.count(marker) == 1
text = text.replace(marker, entry + marker, 1)
log.write_text(text)

hand = Path('docs/handover.md')
text = hand.read_text()
old = '- backlog: negative purpose-form(`映画見に行かなかった`)は unsplit のまま。`映画ばかり見た` の topic 融合も同種 marginal。activity noun/object-purpose ambiguity の closed guard 外 residual と potential past(`見れた`/`泳げた`)honest-None coverage は残る\n'
new = '- backlog: fused negative round-trip(`映画見に行ってこなかった`)は honest-None。`映画ばかり見た` の topic 融合も同種 marginal。activity noun/object-purpose ambiguity の closed guard 外 residual と potential past(`見れた`/`泳げた`)honest-None coverage は残る\n'
assert text.count(old) == 1
text = text.replace(old, new, 1)
old = '- #1007: wo-drop purpose-form object fusion——`明日映画見に行く` を object+目的形へ split し `映画を見に行く予定` として future/past yes/no 到達。time/place-activity guard と round-trip `てきます` inverse も補強 ai-chat #1007/id919\n'
new = '- #1008: negative purpose-form——`映画見に行かなかった` も object+目的形へ split。correction の ungrammatical `を行った` 生成と full purpose correction 無視を closure ai-chat #1008/id pending\n' + old
assert text.count(old) == 1
text = text.replace(old, new, 1)
hand.write_text(text)
print('docs patched')
