from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='## 2026-12-17 #1021: short potential positive write coverage(見れた/泳げた)\n'
entry='''## 2026-12-17 #1022: length quantity units(25メートル泳いだ)

- 問い: #1021 probe で見えた `m/メートル` quantity gap を閉じられるか。単位未登録のままでは `昨日25メートル泳いだ` が object `25メートルを泳いだ` という corruption canonical で write-ack lying していた
- 発見: `EVENT_NUMERIC_QUANTITY_CORE` は `キロメートル/キロ/km` を持つ一方、`メートル/m/センチ系/mm` を欠いていた。そのため `25メートル泳いだ`/`25メートル走った` は intransitive quantity frame に乗らず、drop-wo object frame が numeric length noun を object として steal していた。`100センチ走った` も同型。`歩いた` は drop-wo lexicon 外なので honest fallback だった。positive-to-positive quantity correction(`昨日25メートル泳いだ`→`いや、50メートル泳いだ`)は unit 登録後も既存の quantity correction 設計外で、timeless な独立 memory `50メートル泳いだ` を追加する残件が見えた
- 設計: `EVENT_NUMERIC_QUANTITY_CORE` に length unit family(`メートル/センチメートル/ミリメートル/センチ/m/cm/mm`)を追加し、既存 quantity frame へ乗せる。新しい意味論や unit conversion は入れない——surface memory なので `25m` query は normalize せず既存 loose surface matching で `25メートル` memory を echo する。quantity mismatch query は既存 contract 通り否定せず stored exact surface を返し、ユーザーが mismatch を見られる形にする
- 検証: game1022 fixture(deepcopy isolation)。`25メートル泳いだ` exact/m-variant/bare/timeless/wrong-time/mismatch echo、`25メートル泳げた` potential interaction、`100センチ走った` exact/cm-variant/bare、`2キロメートル歩いた` regression、index canonical corruption 非発生、parse shape を pin。event suite 1623 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU benchmark は noisy だが representative run write avg 8ms/query avg 15ms、baseline worktree との repeated range は overlap
- 境界: unit conversion/`100cm`↔`1m` の等価 normalize、quantity mismatch の明示 yes/no semantics、positive-to-positive quantity correction、movement quantity全般の意味位置は残る。`3mm動いた` は `動いた` activity coverage 外なので本件では開けない

'''
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)
p=Path('docs/handover.md')
s=p.read_text()
old='potential は short positive achievement forms のみ closure で、negative potential/full `られる`/取れた・入れた lexical ambiguity/`m・メートル` quantity unit は残る\n'
new='potential は short positive achievement forms のみ closure で、negative potential/full `られる`/取れた・入れた lexical ambiguity は残る。length quantity unit は #1022 closure、positive-to-positive quantity correction は残る\n'
assert s.count(old)==1
s=s.replace(old,new,1)
old='- #1021: short potential positive write coverage——`映画見れた`/`泳げた` を exact potential surface のまま write/query開通。negative potential/full られる ambiguity は honest fallback 維持 ai-chat #1021/id933\n'
new='''- #1022: length quantity units——`25メートル泳いだ`/`100センチ走った` の object化 corruption を closure。unit conversion/quantity correction は残件
''' + old
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('docs patched')
