from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1059: negative suru quantity correction(いや、3時間確認しなかった / いや、3時間だけ)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1060: negative suru positive inverse(昨日2時間確認しなかった→いや、3時間確認した)

- 問い: quantity付き negative suru targetへの positive correction(`昨日2時間確認しなかった`→`いや、3時間確認した`)が negative memoryを残したまま independent positive writeになり矛盾併存するのを、objectと同じ inverse retractionへ開通できるか。
- 発見: suru quantityはframe prefixに入るため、`negative_positive_correction_match`のsuru分岐でraw adjunct比較が quantity mismatchで落ち、inverse retraction候補から外れていた。object分岐には duration quantityの特別扱いがあったがsuruにはなかった。
- 設計: inverse_positive経路かつ negative側がstrict duration quantityのとき、両側のquantityを剥がしてadjunct比較する。positive inputのquantityがcount/lengthなら duration negativeのinverseではないので retractしない(scopeが直交するため independent writeは矛盾でない)。
- 検証: game1060 fixture(deepcopy isolation。確認/練習は fixed stem lexicon nounで static grep 0にできない既存例外)。full-action/bare/polite/explicit-timeのretraction、adjunct drop/same、clock削除、retraction後の positive exact echo/negative contradiction echo/recallを pin。wrong adjunct/time/action、count/length inputは non-retraction+independent writeを pin。event suite 1661 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU bench(warm)は inverse correction avg 138.4msで object inverse control avg 127.9msと同程度、ai-chat #1060/id974
- 境界: positive targetへの polarity+quantity simultaneous correction(`昨日2時間確認した`→`いや、3時間確認しなかった`)、negative length/count suru、unit conversionは残る。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1059: negative suru quantity correction'''
assert s.count(marker)==1
bullet='''- #1060: negative suru positive inverse——`昨日2時間確認しなかった`→`いや、3時間確認した` の矛盾併存を inverse retractionへ修正。quantity-stripped adjunct比較。positive target polarity+quantity simultaneousは残る ai-chat #1060/id974
'''
s=s.replace(marker,bullet+marker,1)
p.write_text(s)
print('docs1060 inserted')
