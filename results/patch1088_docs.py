from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1087: bare delete-shape routing修正(最後のは嘘)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1088: chain plain query entailment——design-level大物のclosure

- 問い: chain memoryにplain queryが届かないchain-wide write-ack lying gapを解消できるか。
- 設計: clause-substring entailment——stored surfaceがqueried object+stem clauseをverbatim含有すればecho。compound claim guard: stem後続がに/る/よう/te-ki roundtripならreject。
- 発見: guard無しだとpurpose(#1007)/te-ki(#1019)の意図的non-echo設計を破壊——pin conflictで検出しassertive ending限定で両立。leniency設計哲学(echo verbatim真値)とcompound claim設計の境界が明確化。
- 検証: game1088 fixture。event suite 1688 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、bench 9.8ms vs control 9.2ms、ai-chat #1088/id1002
- 境界: `見て行った`型はedge casualty。nagara cancellation、chain第二clause semanticsは残る。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1087: bare delete-shape routing'''
assert s.count(marker)==1
bullet='''- #1088: chain plain query entailment——clause-substring照合でchain-wide gap closure、compound claim guardでpurpose/te-ki設計と両立 ai-chat #1088/id1002
'''
s=s.replace(marker,bullet+marker,1)
import re
s=re.sub(r'chain plain query entailment[^、。]*、','',s,count=1)
s=re.sub(r'te-chainと同じchain surface query gap[^、。]*、','',s,count=1)
p.write_text(s)
print('docs1088 inserted')
