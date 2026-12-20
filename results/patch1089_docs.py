from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1088: chain plain query entailment——design-level大物のclosure
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1089: movement clause entailment(計測館に行って映画を見た)

- 問い: movement frameのchain entailmentをobject frameと同型で開けるか。
- 設計: clause-substring照合。roundtrip positiveのechoはtruthful(訪問は発生)で意図的。
- 検証: game1089 fixture。event suite 1689 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、ai-chat #1089/id1003
- 境界: っ-contracted te-formはguard対象外だがmovement roundtripはassertiveなので実害なし。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1088: chain plain query entailment'''
assert s.count(marker)==1
bullet='''- #1089: movement clause entailment——`計測館に行って映画を見た`へのdestination query開通 ai-chat #1089/id1003
'''
s=s.replace(marker,bullet+marker,1)
p.write_text(s)
print('docs1089 inserted')
