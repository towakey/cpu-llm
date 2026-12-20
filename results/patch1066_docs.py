from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1065: negative write pipeline cost根因修正——regex cache thrash(542ms→50.7ms)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1066: objectless negative input inheritance(昨日映画を見なかった→いや、3時間見なかった)

- 問い: bare object targetへの objectless negative quantity input(`いや、3時間見なかった`)がhonest fallbackなのを inheritanceによるrewriteへ開通できるか。
- 発見: #1062/#1064 addition blockのgateが `topic == qc_topic`を要求していたが、objectless inputのparse topicはverb stem(`見`)でtarget topic(`映画`)と不一致。prefix frameはinputが自分のtopicを持つのでequality必須だが、objectはtargetがtopicを供給するため不要でaction一致が実質guard。
- 設計: block gateからequalityを外しintransitive/movement/suruのsub-blockへ移動。object sub-blockはaction一致のみでinheritance。
- 意図的pin更新: game1051 `addition` pinを #1043 precedentでflip。
- 検証: game1066 fixture(deepcopy isolation)。event suite 1666 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU bench(warm): objectless inheritance avg 15.0ms、explicit control 11.8ms、ai-chat #1066/id980
- 境界: negative length/count suru write、unit conversion、count quantity addition/removal、canonical after-particle movement quantity inputは残る。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1065: negative write pipeline cost根因修正'''
assert s.count(marker)==1
bullet='''- #1066: objectless negative input inheritance——`いや、3時間見なかった`がbare object targetのtopicを引き継いでrewriteへ。game1051 pin flip ai-chat #1066/id980
'''
s=s.replace(marker,bullet+marker,1)
p.write_text(s)
print('docs1066 inserted')
