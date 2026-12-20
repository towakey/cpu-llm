from pathlib import Path
p=Path('docs/handover.md')
s=p.read_text()
old='''- backlog: 他 godan te-ki polite normalization(`買ってきました` 等)は残る。`映画ばかり見た` の topic 融合も同種 marginal。activity noun/object-purpose ambiguity の closed guard 外 residual と potential past(`見れた`/`泳げた`)honest-None coverage は残る
'''
new='''- backlog: 他 godan te-ki polite normalization(`買ってきました` 等)は残る。activity noun/object-purpose ambiguity の closed guard 外 residual と potential past(`見れた`/`泳げた`)honest-None coverage は残る
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''- #1016: transport 来 orthography——`連れて来た`/`持って来る` 系を standard くる surface へ canonicalize。negative/future/correction/cancellation も cross-orthography 到達 ai-chat #1016/id928
'''
new='''- #1017: object ばかり fusion——`映画ばかり見た`/`ばっかり` を弱い event canonical へ closure。negative は意味転換を避け honest reject、future cancellation と quantity approximation collision も pin ai-chat #1017/idXXX
- #1016: transport 来 orthography——`連れて来た`/`持って来る` 系を standard くる surface へ canonicalize。negative/future/correction/cancellation も cross-orthography 到達 ai-chat #1016/id928
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)

p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-17 #1016: transport 来 orthographic variants(連れて来た/持って来る)
'''
entry='''## 2026-12-17 #1017: object ばかり fusion(映画ばかり見た)

- 問い: `昨日映画ばかり見た` が topic `映画ばかり` に融合し、base query から到達しない write-ack lying backlog を閉じられるか
- 発見: past wo-drop frame は `だけ/のみ/こそ` 系の focus particle slot を持つが `ばかり/ばっかり/ばっか` がなく、topic へ融合していた。`ばっかり` だけは wrapper の index-only strip が偶然効く半開きで、canonical surface と query matching は不整合だった。negative `映画ばかり見なかった` は「映画を見なかった」ではなく exclusivity 否定なので、同じ canonical へ落とすと意味が強くなりすぎる。quantity approximation(`3個ばかり`)は既存の counter+ばかり strip が先に効くため衝突しない
- 設計: wo-drop past/future/future-query/nominal-cancel regex の focus marker へ `ばっかり/ばかり/ばっか` を追加。positive/future canonical は既存 `だけ` contract と同じく焦点副詞を落とし、弱い existential event/plan(`映画を見た`/`見る予定`)だけを保存する。negative write は marker 付きを従来通り reject し、`映画を見なかった` への意味転換を避ける。cancellation では marker を topic から分離するため `映画ばかり見るのやめた` が既存 plan delete へ乗る
- 検証: game1017 fixture(干物/蒸留酒/焙煎豆/化石/標本/星座図/古地図/鉱石——insertion 前 grep 0)。casual/polite positive、ばっかり/ばっか variant、future exact/base/timeless/cross-register query が canonical echo。`ばかり` negative write は fallback+index 非生成、future cancellation/repeat cancellation、quantity approximation `3個ばかり` は count canonical維持、positive→negative correction lifecycleを pin
- 検証: event suite 1618 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 7ms/query avg 11ms
- 境界: exclusivity/restriction 意味自体は残さない既存 focus-particle contract で、`映画ばかり見た？` への回答は weak existential echo に留まる。explicit `映画ばかりを見た` の非標準 particle 順、negative の意味保存、`Vてばかり` habitual は対象外

'''
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)
print('docs patched')
