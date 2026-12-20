from pathlib import Path
p=Path('docs/handover.md')
s=p.read_text()
old='''object full-action quantity correction は #1026 closure、movement quantity は intransitive frame 経由で既存 closure、objectless suru full-action quantity correction は #1027 closure、full-action occurrence-count correction は #1028 closure、count-first dual-suru corruption は #1029 closure、objectless count+する/やった correction/standalone corruption は #1030-#1031 closure。duration/count negative quantity、quantity addition/removal、unit conversion、fullwidth digit quantity は残る
- #1031: objectless count+やった correction——`いや、5回やった`/`やりました` も bare-count correction へ開通。standalone/multi-digit/fullwidth の count-first やった write は `5回をやった`/`1を0回やりました` corruption なので honest fallback 化。time/adjunct付き objectless count correction と multi-kanji count corruption は残る ai-chat #1031/id943
'''
new='''object full-action quantity correction は #1026 closure、movement quantity は intransitive frame 経由で既存 closure、objectless suru full-action quantity correction は #1027 closure、full-action occurrence-count correction は #1028 closure、count-first dual-suru corruption は #1029 closure、objectless count+する/やった correction/standalone corruption は #1030-#1031 closure、time/adjunct付き objectless count correction は #1032 closure。duration/count negative quantity、quantity addition/removal、unit conversion、fullwidth digit quantity は残る
- #1032: time/adjunct objectless count correction——`いや、昨日5回やった`/`いや、祖母と5回した` を same-time/exact-adjunct confirmation 付き count retune へ開通。count-less adjunct target も closure。adjunct順序違いと multi-kanji count corruption は残る
- #1031: objectless count+やった correction——`いや、5回やった`/`やりました` も bare-count correction へ開通。standalone/multi-digit/fullwidth の count-first やった write は `5回をやった`/`1を0回やりました` corruption なので honest fallback 化。multi-kanji count corruption は残る ai-chat #1031/id943
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)

p=Path('docs/research-log.md')
s=p.read_text()
anchor='''## 2026-12-17 #1031: objectless count+やった correction(いや、5回やった)
'''
entry='''## 2026-12-17 #1032: time/adjunct objectless count correction(いや、昨日5回した)

- 問い: `いや、昨日5回やった`/`いや、祖母と5回した` の time/adjunct付き objectless light-verb correction を、wrong-time/wrong-adjunct を reject しながら count retune へ閉じられるか
- 発見: #1030/#1031 時点では time/adjunct付き input は bare-count regex に合わず honest fallback だった。単純な substring照合だと `祖母と` target に対する `母と` input が substring として誤マッチすることが probe で分かった。また count-less adjunct target(`昨日祖母と走った`)は、verb除去後の stem が adjunctだけ (`祖母と`) になり、split_event_adjunct が trailing verb 必須なため occurrence_count_event_parts が implicit count 1 を読めていなかった
- 設計: correction input を time prefix + split_event_action_quantity で読み、count+light-verb (`した/しました/やった/やりました`) のみを対象化する。one live discourse target、positive past、single-date、input time は same/omitted、input adjunct は occurrence_count_event_parts の exact adjunct一致のみ許す。substring照合は使わない。occurrence_count_event_parts 内では trailing adjunct-only stem を adjunct と見なす小さな recovery を入れ、count-less adjunct target も implicit count 1 として扱う。input adjunct省略時は従来通り target adjunct を継承する
- 検証: game1032 fixture(deepcopy isolation、算定票/測光館は insertion 前 grep 0)。same adjunct、substring false-positive (`祖母と` target × `母と` input) reject、count-less adjunct target、same/wrong time、explicit-object、movement、standalone guardを pin。#1030 fixture は explicit time が closure になった current behavior へ更新。event suite 1931 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 24ms
- 境界: adjunct順序違い (`駅で祖母と5回した` vs canonical `祖母と駅で…`) は conservative fallback。multi-date target、negative count quantity、multi-kanji count corruption、fullwidth quantity coverage、unit conversion は残る

'''
assert s.count(anchor)==1
s=s.replace(anchor,entry+anchor,1)
p.write_text(s)
print('docs patched')
