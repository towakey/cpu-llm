from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1063: negative drop-wo companion steal修正(昨日母と確認しなかった)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1064: positive-target polarity+quantity addition(昨日確認した→いや、3時間確認しなかった)

- 問い: bare positive targetへの quantity付き negative correctionが全frameでhonest fallbackだった残件を開通できるか。`いや、確認しなかった`(quantityなし)のretractionは既存なので、quantity付きはそのrefinement。
- 設計: #1062 negative additionと同構造で、targetがpositive bareの場合にnegative inputのquantityを挿入しつつpolarity flip。action比較はpolarity差のため `correction_action_matches`。unit scopeはframe別rule(#1062同様)。companion/clockはadjunct+bare結合で保存。
- 意図的pin更新: game1045(movement)/game1061(suru)のbare-target fallback pinを #1043 precedentでflip。
- 検証: game1064 fixture(deepcopy isolation)。event suite 1665 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU bench(warm): suru addition avg 42.0ms、movement addition avg 16.4ms(positive targetではnegative surrogate scanを踏まないため#1062より速い)、ai-chat #1064/id978
- 意味: quantity correction lifecycleは positive/negative × replacement/addition/removal × polarity同時訂正が全frame(intransitive/object/movement/suru)でclosure。
- 境界: objectless negative input inheritance(`いや、3時間見なかった`はobject targetを引き継がない、#1055 positiveと同じasymmetric boundary)、negative write pipeline cost、negative length/count suru write、unit conversion、count quantity addition/removalは残る。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1063: negative drop-wo companion steal修正'''
assert s.count(marker)==1
bullet='''- #1064: positive-target polarity+quantity addition——`昨日確認した`→`いや、3時間確認しなかった` を全frameでrewriteへ。game1045/1061 pin flip。quantity correction lifecycle全frame closure。objectless negative input inheritance、negative write pipeline costは残る ai-chat #1064/id978
'''
s=s.replace(marker,bullet+marker,1)
p.write_text(s)
print('docs1064 inserted')
