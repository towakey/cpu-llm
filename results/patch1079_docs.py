from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1078: companion compound-index+single-と list split(母と映画を見た)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1079: goal/source movement compound-index+`まで` fusion corruption修正

- 問い: `計測館まで歩いた`の`計測館ま` fake key corruptionと、goal/sourceの場所key欠落を修正できるか。
- 発見: `計測館ま`は#1076のloc抽出が`まで`を`で`と誤認した自前のbug。ま-ending rejectで修正(埼玉型は稀なcasualty)。
- 設計: までgoal/からsourceは場所との関与をassertするのでtruthful key。clock/chain markerはfilter。
- 検証: game1079 fixture。event suite 1679 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、ai-chat #1079/id993
- 境界: recipient、transport destination generalization、ながら/ずに chain、design-level各件は残る。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1078: companion compound-index+single-と list split'''
assert s.count(marker)==1
bullet='''- #1079: goal/source movement compound-index——`計測館まで/から歩いた`を場所keyへ。`計測館ま` fusion corruption(#1076自前bug)も修正 ai-chat #1079/id993
'''
s=s.replace(marker,bullet+marker,1)
old='transport destination generalization(`子供を連れて計測館に行った`)、`計測館まで歩いた`の`計測館ま` fusion corruption、`計測館から`source、'
if old in s:
 s=s.replace(old,'transport destination generalization(`子供を連れて計測館に行った`)、',1)
p.write_text(s)
print('docs1079 inserted')
