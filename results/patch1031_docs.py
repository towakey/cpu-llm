from pathlib import Path
p=Path('docs/handover.md')
s=p.read_text()
old='''object full-action quantity correction は #1026 closure、movement quantity は intransitive frame 経由で既存 closure、objectless suru full-action quantity correction は #1027 closure、full-action occurrence-count correction は #1028 closure、count-first dual-suru corruption は #1029 closure、objectless count+する correction/standalone corruption は #1030 closure。duration/count negative quantity、quantity addition/removal、unit conversion、fullwidth digit quantity は残る
- #1030: objectless count+する correction——`昨日3回走った`→`いや、5回した`/`しました` を bare-count correction へ開通。standalone `5回した` は `5を回した` corruption なので numeric-object write guard で honest fallback 化。time/adjunct付き objectless count correction と `5回やった` corruption は残る ai-chat #1030/id942
'''
new='''object full-action quantity correction は #1026 closure、movement quantity は intransitive frame 経由で既存 closure、objectless suru full-action quantity correction は #1027 closure、full-action occurrence-count correction は #1028 closure、count-first dual-suru corruption は #1029 closure、objectless count+する/やった correction/standalone corruption は #1030-#1031 closure。duration/count negative quantity、quantity addition/removal、unit conversion、fullwidth digit quantity は残る
- #1031: objectless count+やった correction——`いや、5回やった`/`やりました` も bare-count correction へ開通。standalone/multi-digit/fullwidth の count-first やった write は `5回をやった`/`1を0回やりました` corruption なので honest fallback 化。time/adjunct付き objectless count correction と multi-kanji count corruption は残る
- #1030: objectless count+する correction——`昨日3回走った`→`いや、5回した`/`しました` を bare-count correction へ開通。standalone `5回した` は `5を回した` corruption なので numeric-object write guard で honest fallback 化。time/adjunct付き objectless count correction は残る ai-chat #1030/id942
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)

p=Path('docs/research-log.md')
s=p.read_text()
anchor='''## 2026-12-17 #1030: objectless count+する correction(いや、5回した)
'''
entry='''## 2026-12-17 #1031: objectless count+やった correction(いや、5回やった)

- 問い: `5回した` と同じ light-verb correction の casual variant `いや、5回やった` を count correction へ閉じ、standalone count-first やった write の object corruption を止められるか
- 発見: `5回やった` は `5回をやった`、multi-digit polite は `1を0回やりました` として write-ack され、correction でも target count を変えず independent corruption を追加していた。drop-wo regex の split は dual-suru と同じで、single digit は topic 全体が `5回`、multi-digit は先頭 digit+late quantity に分かれる。fullwidth も同型だった
- 設計: #1029 の count-first drop-wo guard の action 集合へ `やった/やりました` を追加し、object parse を reject する。`確認/予約` と違って後続の suru frame はないため standalone は honest fallback。correction 側は BARE_COUNT_CORRECTION_RE に `やった/やりました` を足し、#1030 と同じ bare-count lifecycle に乗せる。retrieval/matcher には触れない
- 検証: game1031 fixture(deepcopy isolation、検査票は insertion 前 grep 0)。casual/polite correction、count metadata/no independent write、standalone fallback、multi-digit/fullwidth guard、ordinary object `検査票やった` 非退行、dual-suru `5回確認した` 非退行を pin。event suite 1930 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 9ms/query avg 23ms
- 境界: `いや、昨日5回やった`/`いや、母と5回やった` の time/adjunct付き objectless correction は honest fallback。multi-kanji count (`二十回やった`→`二を十回やった`、`二十回走った`→`二を十回走った`) は依然 corruption。negative count quantity、fullwidth quantity coverage、unit conversion は残る

'''
assert s.count(anchor)==1
s=s.replace(anchor,entry+anchor,1)
p.write_text(s)
print('docs patched')
