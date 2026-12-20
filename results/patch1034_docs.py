from pathlib import Path
p=Path('docs/handover.md')
s=p.read_text()
old='''time/adjunct付き objectless count correction は #1032 closure、multi-kanji count は #1033 closure。duration/count negative quantity、quantity addition/removal、unit conversion、fullwidth digit quantity、non-count multi-kanji quantity corruption は残る
- #1033:'''
new='''time/adjunct付き objectless count correction は #1032 closure、multi-kanji count は #1033 closure、fullwidth occurrence count は #1034 closure。duration/count negative quantity、quantity addition/removal、unit conversion、fullwidth non-count quantity、non-count multi-kanji quantity corruption は残る
- #1034: fullwidth occurrence count——`２回走った`/`２０回確認した` を fake object/topic fusion ではなく correct count metadata 付き memory へ開通。width-mixed correction、explicit-object、movement/ni-drop も closure。negative countとstandalone count-first やったは honest fallback、fullwidth non-count quantity は残る
- #1033:'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)

p=Path('docs/research-log.md')
s=p.read_text()
anchor='''## 2026-12-17 #1033: multi-kanji occurrence count(二十回走った)
'''
entry='''## 2026-12-17 #1034: fullwidth occurrence count(２回走った)

- 問い: `２回走った`/`２０回確認した` の fullwidth digit count を、fake object/topic fusion ではなく count semantics へ閉じられるか
- 発見: fullwidth digit は quantity lexicon 外で、intransitive は `２回を走った` の fake object、explicit-object/movement は `２回査収票`/`２回測距館` の topic fusion になっていた。dual suru と objectless やった は既存 guard で honest fallback だった。Python int は fullwidth digit をそのまま数値化できるため、surface normalization を入れなくても count metadata へ乗せられることが分かった
- 設計: count numeric core と count correction regex群へ fullwidth digit を追加し、ni-drop movement extraction も揃えた。surfaceは保持し、count metadataがauthoritativeなので query renderingは算用数字(`昨日2回走った。`)。width-mixed correction(ASCII target×fullwidth input、その逆)も同じ metadata lifecycle に乗る。parity guardとして negative unsupported modifier、counter compound(`２回目`)、quantity modifier strip(`２回ぐらい/だけ/も`)、quantity pseudo-topic guardを fullwidth/multi-kanji へ拡張した。negative count は scope ambiguity のまま honest fallback
- 検証: game1034 fixture(deepcopy isolation、検収票/検査暗記/測量館は insertion 前 grep 0)。intransitive write/fullwidth+ASCII exact/recall、suru full-action correction、objectless/bare/width-mixed correction、explicit-object、movement explicit/ni-drop、modifier normalization、ordinal/pseudo-topic guard、standalone count-first やった fallback、negative count fallback、fullwidth zero guardを pin。#1029/#1031 fixture も意図的な fullwidth coverage 変更へ更新。event suite 1933 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 27 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 7ms/query avg 16ms
- 境界: fullwidth non-count quantity(`２時間`/`２個`/`２メートル`)は依然 corruption/backlog。negative count quantity、quantity addition/removal、unit conversion、`一万万` 型の複合万表記、multi-date count correction は残る。`２回ぐらい/だけ/も` は既存ASCIIと同じ modifier-strip contract で exact count surface に寄せる

'''
assert s.count(anchor)==1
s=s.replace(anchor,entry+anchor,1)
p.write_text(s)
print('docs patched')
