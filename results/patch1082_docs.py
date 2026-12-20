from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1081: transfer recipient compound-index(母に手紙を送った)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1082: ながら simultaneous-activity chain write(走りながら音楽を聞いた)

- 問い: ながら並行activity chainのwrite coverageを開けるか。
- 設計: primary=main-clause object、background stemをcore compound keyへ(multi-event semanticsでcorrection guard自動保護)。impl先頭でearly routing——parse失敗時は即honest-Noneでgeneral frame leakageを防止。
- 発見: quantity-led variantがchain reject後にquantity reorder frameへ漏れmeaning-changing corruption化するleak。frame interactionはcoverage開放時に必ず露出する。
- 検証: game1082 fixture。event suite 1682 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、bench差なし、ai-chat #1082/id996
- 境界: ずに-negative chain、plain query照合(chain共通gap)、intransitive主句variantは残る。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1081: transfer recipient compound-index'''
assert s.count(marker)==1
bullet='''- #1082: ながら chain write——`走りながら音楽を聞いた`をobject primary+stem compoundで開通。quantity leakageはearly routingで防止 ai-chat #1082/id996
'''
s=s.replace(marker,bullet+marker,1)
s=s.replace('ながら/ずに chain、','ずに-negative chain、',1)
p.write_text(s)
print('docs1082 inserted')
