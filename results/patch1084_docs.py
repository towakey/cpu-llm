from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1083: ずに negative-circumstance chain write(映画を見ずに寝た)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1084: adjunct付きたり write(母と泳いだりした)

- 問い: adjunct付きたり-listing writeのcoverageを開けるか。
- 設計: tari regexにchain frameと同じadjunct slotを載せる最小変更。companion/place compound extractionが無償compose。
- 検証: game1084 fixture。event suite 1684 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、ai-chat #1084/id998
- 境界: `昨日朝泳いだりした`の朝は時間語lexical issue(夕方/夜と同根)で残る。chain plain query entailmentはdesign-level gap。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1083: ずに negative chain write'''
assert s.count(marker)==1
bullet='''- #1084: adjunct付きたり write——`母と泳いだりした`をadjunct slot追加で開通、companion/place extraction compose ai-chat #1084/id998
'''
s=s.replace(marker,bullet+marker,1)
s=s.replace('adjunct付きたり(\`母と泳いだりした\`はhonest-None)、','',1)
p.write_text(s)
print('docs1084 inserted')
