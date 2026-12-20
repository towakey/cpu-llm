from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1082: ながら simultaneous-activity chain write(走りながら音楽を聞いた)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1083: ずに negative-circumstance chain write(映画を見ずに寝た)

- 問い: ずに negative chainのwrite coverageを開けるか。
- 設計: main clause intransitiveをprimary、negated objectをcore compound keyへ。`ずに`含有surfaceは無条件でchain parseかhonest-None——general frameはずにを正しく扱えない。
- 発見: future variantがplan frameへ漏れるcorruption。subordinate marker含有surfaceの無条件routingが必要。
- 副次確認: polarity-inverse echoは全frame双方向対称でecho verbatim真値の意図的設計(quantity leniencyと同根)。偽りのassertはなくlyingではない。
- 検証: game1083 fixture、te_chain_negative_rejected pin意図的flip。event suite 1683 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、ai-chat #1083/id997
- 境界: chain plain query照合(共通gap)、ながらintransitive variantは残る。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1082: ながら chain write'''
assert s.count(marker)==1
bullet='''- #1083: ずに negative chain write——`映画を見ずに寝た`をintransitive primary+negated object compoundで開通。ずにsurface無条件routing ai-chat #1083/id997
'''
s=s.replace(marker,bullet+marker,1)
s=s.replace('ずに-negative chain、','',1)
p.write_text(s)
print('docs1083 inserted')
