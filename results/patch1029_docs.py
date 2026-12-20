from pathlib import Path
p=Path('docs/handover.md')
s=p.read_text()
old='''object full-action quantity correction は #1026 closure、movement quantity は intransitive frame 経由で既存 closure、objectless suru full-action quantity correction は #1027 closure、full-action occurrence-count correction は #1028 closure。duration/count negative quantity、quantity addition/removal、unit conversion は残る
- #1028: full-action occurrence-count correction——`昨日3回走った`→`いや、5回走った` を independent write ではなく count metadata retune へ開通。intransitive/suru/explicit-object/movement、implicit count target、cross-register を closure ai-chat #1028/id940
'''
new='''object full-action quantity correction は #1026 closure、movement quantity は intransitive frame 経由で既存 closure、objectless suru full-action quantity correction は #1027 closure、full-action occurrence-count correction は #1028 closure、count-first dual-suru corruption は #1029 closure。duration/count negative quantity、quantity addition/removal、unit conversion、fullwidth digit quantity は残る
- #1029: count-first dual-suru corruption——`5回確認した`/`10回予約しました` が `5回を確認した`/`1を0回確認した` corruption ではなく quantity adjunct 付き suru memory として開通。fullwidth count は unsupported quantity のまま honest fallback 化 ai-chat #1029/idTBD
- #1028: full-action occurrence-count correction——`昨日3回走った`→`いや、5回走った` を independent write ではなく count metadata retune へ開通。intransitive/suru/explicit-object/movement、implicit count target、cross-register を closure ai-chat #1028/id940
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)

p=Path('docs/research-log.md')
s=p.read_text()
anchor='''## 2026-12-17 #1028: full-action occurrence-count correction(いや、5回走った)
'''
entry='''## 2026-12-17 #1029: count-first dual-suru corruption(5回確認した)

- 問い: `5回確認した`/`10回予約しました` の count-first dual object/suru form を、`5回を確認した` や multi-digit split 後の `1を0回確認した` という unreachable corruption ではなく、natural query へ届く quantity adjunct 付き suru memory へ閉じられるか
- 発見: `確認`/`予約` は object verb としても suru noun としても使える dual stem で、positive write では drop-wo frame が objectless suru frameより先に走る。`5回確認した` は regex 上 topic `5回`+action `確認した` に split され、occurrence count が confirmable object のように canonical 化されていた。multi-digit では先頭 digit だけ topic に残り、残りが late quantity へ分かれてさらに壊れていた。正しい canonical(`昨日5回確認した`、topic `確認`)を直接注入すると exact/bare/count-only/recall query は既存 count semantics で全て到達できた
- 設計: drop-wo candidate では topic+late-quantity を再連結して count-first shape を検査し、`確認した/確認しました/予約した/予約しました` に限って object parse を reject する。後続の既存 suru frame が quantity/topic/action を正しく保持するため、新しい retrieval/matcher 規則は追加しない。fullwidth digit count は quantity lexicon 自体が未対応で、suru topic へ fuse する別 corruption になるため positive write を honest fallback に倒す guard を追加した。fullwidth quantity normalization 自体は scope 外
- 検証: game1029 fixture(deepcopy isolation。確認/予約は stem lexicon 固定で static grep 0 にできないが、母と7回/点検票/7回確認/8回予約は insertion 前 grep 0)。casual/polite、companion、multi-digit、ordinary object `点検票確認した` 非退行、fullwidth honest reject、exact/bare/count-only/recall reachability、index key/no fake object を pin。event suite 1928 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 17ms。#1028 の correction lifecycle とも合成し、`昨日3回確認した`→`いや、7回確認した` が count retune になることを probe 確認
- 境界: bare objectless count+する(`5回した`)は依然 `5を回した` corruption。negative count quantity、quantity追加/削除、fullwidth digit quantity coverage、unit conversion は残る。`3個確認した` の object-count expression は別 coverage backlog

'''
assert s.count(anchor)==1
s=s.replace(anchor,entry+anchor,1)
p.write_text(s)
print('docs patched')
