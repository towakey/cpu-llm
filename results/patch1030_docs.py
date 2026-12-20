from pathlib import Path
p=Path('docs/handover.md')
s=p.read_text()
old='''object full-action quantity correction は #1026 closure、movement quantity は intransitive frame 経由で既存 closure、objectless suru full-action quantity correction は #1027 closure、full-action occurrence-count correction は #1028 closure、count-first dual-suru corruption は #1029 closure。duration/count negative quantity、quantity addition/removal、unit conversion、fullwidth digit quantity は残る
- #1029: count-first dual-suru corruption——`5回確認した`/`10回予約しました` が `5回を確認した`/`1を0回確認した` corruption ではなく quantity adjunct 付き suru memory として開通。fullwidth count は unsupported quantity のまま honest fallback 化 ai-chat #1029/id941
'''
new='''object full-action quantity correction は #1026 closure、movement quantity は intransitive frame 経由で既存 closure、objectless suru full-action quantity correction は #1027 closure、full-action occurrence-count correction は #1028 closure、count-first dual-suru corruption は #1029 closure、objectless count+する correction/standalone corruption は #1030 closure。duration/count negative quantity、quantity addition/removal、unit conversion、fullwidth digit quantity は残る
- #1030: objectless count+する correction——`昨日3回走った`→`いや、5回した`/`しました` を bare-count correction へ開通。standalone `5回した` は `5を回した` corruption なので numeric-object write guard で honest fallback 化。time/adjunct付き objectless count correction と `5回やった` corruption は残る
- #1029: count-first dual-suru corruption——`5回確認した`/`10回予約しました` が `5回を確認した`/`1を0回確認した` corruption ではなく quantity adjunct 付き suru memory として開通。fullwidth count は unsupported quantity のまま honest fallback 化 ai-chat #1029/id941
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)

p=Path('docs/research-log.md')
s=p.read_text()
anchor='''## 2026-12-17 #1029: count-first dual-suru corruption(5回確認した)
'''
entry='''## 2026-12-17 #1030: objectless count+する correction(いや、5回した)

- 問い: `昨日3回走った` の直後の natural correction `いや、5回した` を count correction へ閉じ、standalone `5回した` が作る `5を回した` corruption を止められるか
- 発見: `5回した` は activity noun がない objectless light-verb form だが、drop-wo frame が `回した` を object verb 回すと読み、`5`/`10`/`５` を object index にした unreachable memory (`5を回した`/`5を母と回した`) を write-ack していた。correction でも同じ independent corruption が追加され、target count は変わらなかった。一方 `いや、5回だけ` は既存 bare-count correction で intransitive/suru/object/movement の count metadata を正しく retune できていた
- 設計: `5回した`/`5回しました` は `5回だけ` と同じ count correction  evidence と見なし、BARE_COUNT_CORRECTION_RE の終端だけへ追加する。retrieval/matcher には触れない。standalone write 側では numeric topic+`…を…回した/回しました` canonical を reject し、objectless count+する を honest fallback に倒す。explicit numeric object (`5を回した`) も同じ canonical になるが、裸数字は retrievable object noun ではないため rejection 側が truthful
- 検証: game1030 fixture(deepcopy isolation、照合暗記/陶器皿/観測館は insertion 前 grep 0)。intransitive、suru polite input、explicit-object、movement、count metadata/no independent write、standalone/time付き fallback、fullwidth/multi-digit/numeric-object guard、regex shape を pin。event suite 1929 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 10ms/query avg 27ms
- 境界: `いや、昨日5回した`/`いや、母と5回した` の explicit time/adjunct付き objectless correction は honest fallback。`5回やった`/`10回やりました` は依然 `5回をやった`/`1を0回やりました` corruption。negative count quantity、multi-kanji count (`二十回`)、fullwidth quantity coverage、unit conversion は残る。bare-count 既存 contract 通り target surface は残し count metadata が authoritative

'''
assert s.count(anchor)==1
s=s.replace(anchor,entry+anchor,1)
p.write_text(s)
print('docs patched')
