from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1076: location adjunct compound-index+root fix 3件(計測館で映画を見た)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1077: movement-first object chain(計測館に行って映画を見た)

- 問い: explicit reject guardでhonest-None化されていたmovement-first object chainを真のmulti-event parseで開通できるか。
- 設計: destination primary+object compound-index。chain内quantityは未対応reject。guard撤去、parse失敗は従来通りhonest-None。
- pin flip: `movement_chain_rejected`はまさにこの入力のrejectをassert——#1043 precedentで意図的flip(reject設計の前提消滅)。
- 検証: game1077 fixture。event suite 1677 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、ai-chat #1077/id991
- 境界: chain second-clause volitional/negativeは緩い許容(count/date positive扱い)、chain surface内loc/destination抽出、夕方/夜時間語、design-level各件は残る。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1076: location adjunct compound-index'''
assert s.count(marker)==1
bullet='''- #1077: movement-first object chain——`計測館に行って映画を見た`をdestination primary+object compoundで開通。reject pinは意図的flip ai-chat #1077/id991
'''
s=s.replace(marker,bullet+marker,1)
old='chain surface内のloc抽出(要clause分割)、たり memoryへのplain query entailment'
if old in s:
 s=s.replace(old,'chain surface内のloc抽出(要clause分割)、chain second-clause volitional/negativeのcount/date semantics、夕方/夜時間語reject、たり memoryへのplain query entailment',1)
p.write_text(s)
print('docs1077 inserted')
