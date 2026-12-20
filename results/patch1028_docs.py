from pathlib import Path
p=Path('docs/handover.md')
s=p.read_text()
old='''object full-action quantity correction は #1026 closure、movement quantity は intransitive frame 経由で既存 closure、objectless suru full-action quantity correction は #1027 closure。duration/count negative quantity、quantity addition/removal、count occurrence correction、unit conversion は残る
- #1027: objectless suru quantity correction——`昨日確認作業を2時間した`→`いや、3時間した` を conservative replacement へ開通。standalone objectless duration+する write は pseudo-topic corruption なので honest fallback 化 ai-chat #1027/id939
'''
new='''object full-action quantity correction は #1026 closure、movement quantity は intransitive frame 経由で既存 closure、objectless suru full-action quantity correction は #1027 closure、full-action occurrence-count correction は #1028 closure。duration/count negative quantity、quantity addition/removal、unit conversion は残る
- #1028: full-action occurrence-count correction——`昨日3回走った`→`いや、5回走った` を independent write ではなく count metadata retune へ開通。intransitive/suru/explicit-object/movement、implicit count target、cross-register を closure
- #1027: objectless suru quantity correction——`昨日確認作業を2時間した`→`いや、3時間した` を conservative replacement へ開通。standalone objectless duration+する write は pseudo-topic corruption なので honest fallback 化 ai-chat #1027/id939
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)

p=Path('docs/research-log.md')
s=p.read_text()
anchor='''## 2026-12-17 #1027: objectless suru quantity correction(いや、3時間した)
'''
entry='''## 2026-12-17 #1028: full-action occurrence-count correction(いや、5回走った)

- 問い: `昨日3回走った` の直後の natural correction `いや、5回走った` を、timeless independent write ではなく既存 count semantics への retune へ閉じられるか
- 発見: full-action form は intransitive/suru/movement で count付き independent memory を追加し、explicit-object form も timeless duplicate を作っていた。既存の `のは5回だけ` / bare `5回だけ` correction は surface を書き換えず count metadata を authoritative にする設計で、query rendering は corrected count を返す。full-action form だけがその lifecycle に乗っていなかった。`0回走った` は positive occurrence correction として不整合なので対象外にする必要もあった
- 設計: object/intransitive/suru/movement の action parts から occurrence count を読む helper を追加し、input count必須・target count は implicit 1 も許す。target は one live discourse target、positive past、single-date、same/omitted time、same/omitted adjunct、same action surface family。explicit-object input は topic一致、intransitive/suru は topic一致、movement は objectless inputまたは destination/companion adjunct一致を要求する。replacement は surface rewrite ではなく既存 `count` correction kind を返し、`collapse_semantic_past_event_group`+`set_event_count` に委ねる。duration/length 等其他 quantity を持つ target、negative/future、multi-date、0回 input は fallback
- 検証: game1028 fixture(deepcopy isolation、計量暗記/絵皿/計測館は insertion 前 grep 0)。intransitive explicit/implicit target、companion inheritance/input、suru、explicit-object、movement objectless/explicit-destination、wrong action/time/destination guard、duration target guard、0回 helper guard、count metadata/no-independent-write を pin。event suite 1927 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 15ms
- 境界: objectless object-action input(`いや、5回割った`)は write coverage 自体がなく fallback。objectless bare suru count(`いや、5回した`)と counter-first dual suru corruption(`5回確認した`→`5回を確認した`)は残る。mismatch action/time/adjunct input は valid standalone write として残りうる既存 contract。quantity addition/removal、negative count quantity、unit conversion は残る

'''
assert s.count(anchor)==1
s=s.replace(anchor,entry+anchor,1)
p.write_text(s)
print('docs patched')
