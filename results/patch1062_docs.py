from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1061: positive suru polarity+quantity simultaneous correction(昨日2時間確認した→いや、3時間確認しなかった)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1062: negative quantity addition(昨日確認しなかった→いや、3時間確認しなかった)

- 問い: bare negative targetへの quantity付き negative correctionが全frame(intransitive/object/movement/suru)でhonest fallbackだった systematic gapを開通できるか。#1053-#1055 positive additionのnegative版。
- 設計: negative correction pipelineに addition branch追加。targetが bare negativeで inputが quantity付き negative、same topic/time/action/adjunctなら quantity挿入rewrite。unit scopeはframe別replacement ruleに倣う: intransitive/movement/objectはduration+length、suruはstrict durationのみ(#1058 write contract)。companion/clockはquantityなしtargetで `bare` slotに入るため adjunct+bare結合で保存・比較。
- 意図的pin更新: game1044 `add_quantity` pinがこのfallbackをassertしていたため #1043 precedentでflip。
- 検証: game1062 fixture(deepcopy isolation。困り/泳ぎ/映画/測時台は確立済みfixture noun)。event suite 1663 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU bench(warm): movement addition avg 17.0ms、suru addition avg 251.6ms(bare targetではreplacement branchが早期returnせず negative pipeline scan cost、#1058 backlogと同根)、ai-chat #1062/id976
- 境界: positive bare targetへの polarity+quantity addition(全frame)は残る。bare negative suru writeのadjunct corruption(`昨日母と確認しなかった`→`母とを` surface corruption)はwrite側pre-existing bugとして発見、残件。negative write pipeline cost、negative length/count suru、unit conversionは残る。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1061: positive suru polarity+quantity simultaneous correction'''
assert s.count(marker)==1
bullet='''- #1062: negative quantity addition——`昨日確認しなかった`→`いや、3時間確認しなかった` を全frameでrewriteへ。game1044 pin flip。positive bare target polarity+quantity addition、bare negative suru write adjunct corruption(`母とを`)は残る ai-chat #1062/id976
'''
s=s.replace(marker,bullet+marker,1)
p.write_text(s)
print('docs1062 inserted')
