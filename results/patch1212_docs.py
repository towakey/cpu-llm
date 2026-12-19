from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
entry='''## 2026-12-19 #1212: activity+ついで fusion guard

- 問い: activity+ついで fusion(`散歩ついでにパンを買った`)をclosureできるか。
- 発見: scan 224——`散歩ついでにパンを買った`→canonical`パンを散歩買った`(ついでに drop+activity動詞融合のnonsense surface——意味変更write-ack lying)、`買い物ついでに寄った`/`通勤ついでに寄った`→junk key`買い物ついで`/`通勤ついで`、`出張ついでに観光した`→suru frameでnon-corruption(不整合)。bare`ついでにパンを買った`はついでに clean dropでtruthful。
- 設計: input guardでhonest-None化——purpose/errand adjunctを表現するframe不在。time strip probe(`^EVENT_TIME_PATTERN`除去後に`[noun]{2,10}(の)?ついでに`match)でbare`ついでに`を保護——time word末尾の日/朝/夜がnoun誤認されるfalse positiveを構造回避。
- 検証: bools false 0(環境artifact除く)、全battery green。
- 境界: ついでtruthful coverage化(main activity+errand両索引)は複文split設計級。`がてら`は元来honest-None。

'''
marker='## 2026-12-19 #1211:'
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)
print('log1212 updated')
h=Path('docs/handover.md')
t=h.read_text()
bullet='- #1212: activity+ついで fusion guard——`散歩ついでにパンを買った`→`パンを散歩買った` nonsense surface corruption等をhonest-None化。ai-chat #1212/idXXX\n'
marker2='- #1211:'
assert t.count(marker2)==1
t=t.replace(marker2,bullet+marker2,1)
h.write_text(t)
print('handover1212 updated')
