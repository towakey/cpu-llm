from pathlib import Path

log = Path('docs/research-log.md')
text = log.read_text()
entry = '''## 2026-12-17 #1009: fused negative round-trip purpose movement(映画見に行ってこなかった)

- 問い: `昨日映画見に行ってこなかった` が fused write では honest-None で、explicit `映画を見に行ってこなかった` だけ generic negative object frame に受理される非対称を閉じられるか
- 発見: parser gap は2点だけだった。negative movement surrogate が `行ってこなかった`/`行ってきませんでした` の polarity pair を持たず、fused write を positive movement surrogate へ戻せない。さらに cross-register negative matcher は direct/godan negative だけを導出し、te-くる の irregular negative `行ってこなかった`↔`行ってきませんでした` を同一 surface とみなせなかった。#1007/#1008 の purpose split/correction preservation は mapping 追加だけでそのまま効いた
- 設計: movement negative lexicon に `行ってこなかった`→`行ってきた`、`行ってきませんでした`→`行ってきました` を追加。negative surface matcher には masu stem が `てき` で終わる場合の `てこなかった` equivalence を追加——これは movement 専用 lexicon ではなく te-くる negative の一般形なので object round-trip negative にも正しく効く
- 検証: game1009 fixture(螺鈿鏡/蒔絵硯/蛇目傘立て/象牙印/銀蒔絵/錫制杯/黒柿盆——exact-string pin で collision 回避)。casual/polite fused write が full/fused/timeless/cross-register query へ echo。wrong time/action、plain negative(`行かなかった`)、base action(`見なかった`)は exact-action contract で honest fallback。positive query への negative contradiction echo は維持。bare/full correction の双方向 polarity replacement は `を行ってきた` corruption や stale negative を作らないことを index state で pin
- 検証: event suite 1610 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 11ms/query avg 17ms
- 境界: 他 movement round-trip negative(`入ってこなかった`/`連れて行ってこなかった`)の movement-frame/fused coverage は残る——explicit object 版の一部は generic negative object frame に既に受理される。compound purpose stem、closed guard 外 lexical ambiguity、external adjunct 付き correction は #1007/#1008 と同じ境界

'''
marker = '## 2026-12-17 #1008: negative purpose-form movement(映画見に行かなかった)\n'
assert text.count(marker) == 1
text = text.replace(marker, entry + marker, 1)
log.write_text(text)

hand = Path('docs/handover.md')
text = hand.read_text()
old = '- backlog: fused negative round-trip(`映画見に行ってこなかった`)は honest-None。`映画ばかり見た` の topic 融合も同種 marginal。activity noun/object-purpose ambiguity の closed guard 外 residual と potential past(`見れた`/`泳げた`)honest-None coverage は残る\n'
new = '- backlog: 他 movement round-trip negative(`入ってこなかった`/`連れて行ってこなかった`)の fused coverage は残る。`映画ばかり見た` の topic 融合も同種 marginal。activity noun/object-purpose ambiguity の closed guard 外 residual と potential past(`見れた`/`泳げた`)honest-None coverage は残る\n'
assert text.count(old) == 1
text = text.replace(old, new, 1)
old = '- #1008: negative purpose-form——`映画見に行かなかった` も object+目的形へ split。correction の ungrammatical `を行った` 生成と full purpose correction 無視を closure ai-chat #1008/id920\n'
new = '- #1009: fused negative round-trip——`映画見に行ってこなかった` 開通。te-くる negative cross-register equivalence も補強\n' + old
assert text.count(old) == 1
text = text.replace(old, new, 1)
hand.write_text(text)
print('docs patched')
