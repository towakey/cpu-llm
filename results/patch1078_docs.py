from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1077: movement-first object chain(計測館に行って映画を見た)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1078: companion compound-index+single-と list split(母と映画を見た)

- 問い: companionがsurfaceにassertされるのに`母の経験は？`否定するwrite-ack lyingと、2-element noun-listのfusionを解消できるか。
- 設計: companion adjunctをcompound key化(person keyは`母が来た`で既存design)。single-と splitはcompanion-first guardが既にdisambiguationを担うため>=1へ緩和。
- root発見: yes/no plan queryのreverse mapがlast-write-winsでcompound key存在時にprimary誤認。topic_for_eventで修正。
- pin更新3件: game996意図的flip、movement_extendedはrecall truncationでexact query検証へ。truncationはmemory存在するのでlyingではない。
- 検証: game1078 fixture。event suite 1678 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、ai-chat #1078/id992
- 境界: recipient/source、transport destination generalization、`計測館ま` fusion corruption、ながら/ずに chain、person recall truncation設計、design-level各件は残る。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1077: movement-first object chain'''
assert s.count(marker)==1
bullet='''- #1078: companion compound-index+single-と list split——`母と映画を見た`をperson keyへ、2-element listのfusion解消。yes/no reverse map primary誤認のroot修正 ai-chat #1078/id992
'''
s=s.replace(marker,bullet+marker,1)
old='chain surface内のloc抽出(要clause分割)、chain second-clause volitional/negativeのcount/date semantics、夕方/夜時間語reject、たり memoryへのplain query entailment'
if old in s:
 s=s.replace(old,'recipient/source compound-index(`母に送った`/`母からもらった`)、transport destination generalization(`子供を連れて計測館に行った`)、`計測館まで歩いた`の`計測館ま` fusion corruption、`計測館から`source、ながら/ずに chain、person recall truncation設計、chain surface内のloc抽出(要clause分割)、chain second-clause volitional/negativeのcount/date semantics、夕方/夜時間語reject、たり memoryへのplain query entailment',1)
p.write_text(s)
print('docs1078 inserted')
