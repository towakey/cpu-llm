from pathlib import Path
path = Path('docs/research-log.md')
text = path.read_text()
entry = '''## 2026-12-17 #1006: excess-form plain entailment(飲みすぎた→飲んだ？)

- 問い: backlog だった excess-form plain query leniency——`昨日ビール飲みすぎた` memory が `昨日ビール飲んだ？` に到達しない問題を、compound overreach なしに開通できるか
- 発見: write/composite frame は既に excess event を正しく canonicalize し、exact excess query も到達していた。欠けていたのは retrieval の entailment だけ。一方 plain memory は excess を含意しないため、既存の symmetric surface normalization に excess reduction を入れると逆方向 overreach(`飲んだ` memory が `飲みすぎた？` に答える)になる
- 設計: stored action のみを reduce する directional matcher。excess suffix(`すぎた/過ぎた/すぎました/過ぎました`)を剥がした masu stem から plain/polite past candidates を形態的に生成する——ichidan/suru系は `stem+た`、godan は既存 euphony mapping、ra-row godan は `り`→`った`。候補集合なので曖昧な stem を1つに決め打ちしない。invalid candidate は write-validated query surfaceと一致しないため harmless。object/date/quantity filter は通常通り先に適用
- 検証: game1006 fixture(柚子茶/焼き芋——exact-string pin で collision 回避)。full/wo-drop/polite plain query が verbatim excess memory を echo、wrong action は honest fallback、plain memory は excess queryに答えない direction guard、objectless `寝すぎた`→`寝た？` も開通。helper は 飲み/食べ/寝/働き/走り/やり/話し/残業し/使い/見 を pin。event suite 1607 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 7ms/query avg 14ms
- 境界: simple past/polite past query に対する stored excess のみ。progressive/potential query から excess memory への aspect entailment、te-chain 内部の excess、excess query に対する plain memoryの逆方向は対象外(逆方向は意味的に不正)

'''
marker = '## 2026-12-17 #1005: strict-future/past query routing(明日飲んだ？)\n'
assert text.count(marker) == 1
path.write_text(text.replace(marker, entry + marker))

path = Path('docs/handover.md')
text = path.read_text()
old = '- backlog: excess-form plain query leniency——`昨日ビール飲みすぎた` の memory が `昨日ビール飲んだ？` plain query に到達しない(excess-form query は到達)。excess は plain action を含意するが godan stem→past 復元が曖昧で design 級。三人称 subject object-write(`母がカレー作った`→`カレーを母が作った`)は文法的に valid で truthfulness 維持と判定し非 corruption\n'
new = '- note: 三人称 subject object-write(`母がカレー作った`→`カレーを母が作った`)は文法的に valid で truthfulness 維持と判定し非 corruption。excess-form plain entailment は #1006 で closure\n'
assert text.count(old) == 1
text = text.replace(old, new)
old = '- #1005: strict-future/past query routing——`明日飲んだ？` 系の reject が time-strip/generic topic fallback で bypass され past memory を echo していた構造を closure。`来年` classification と逆方向 tense mismatch は backlog ai-chat #1005/id917\n'
new = '- #1006: excess-form plain entailment——`飲みすぎた` memory が plain/polite/wo-drop `飲んだ？` に到達。stored-sideのみ reduce する directional candidate matching で逆方向 overreach なし\n- #1005: strict-future/past query routing——`明日飲んだ？` 系の reject が time-strip/generic topic fallback で bypass され past memory を echo していた構造を closure。`来年` classification と逆方向 tense mismatch は backlog ai-chat #1005/id917\n'
assert text.count(old) == 1
path.write_text(text.replace(old, new))
print('docs patched')
