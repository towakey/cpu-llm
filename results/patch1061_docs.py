from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1060: negative suru positive inverse(昨日2時間確認しなかった→いや、3時間確認した)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1061: positive suru polarity+quantity simultaneous correction(昨日2時間確認した→いや、3時間確認しなかった)

- 問い: #1048 intransitive/#1051 objectでclosure済みの polarity+quantity同時訂正をsuru frameでも開通できるか。
- 発見: negative correction pipelineの positive target branch群にsuruがなかった。実装時、negative input `しなかった`とpositive target `した`のpolarity差で `past_action_surface_match` が落ちるのがroot causeで、`correction_action_matches`(polarity正規化)が必要だった。
- 設計: `positive_duration_quantity_suru_event_parts` helper追加。suru shapeは movement constructorと同じ(time+adjunct+quantity+topic+action)なので `quantity_corrected_movement_event` を再利用。target register/time/adjunct/clockを保ちinput action surfaceでrewrite。count/length/malformed、wrong time/action/adjunctは開けない。
- 検証: game1061 fixture(deepcopy isolation。確認/練習は fixed stem lexicon nounで static grep 0にできない既存例外)。event suite 1662 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU bench(warm) correction avg 131.7ms(object control 38.8ms、negative input parse pipeline costと同根)、ai-chat #1061/id975
- 意味: suru frameの quantity correction lifecycleは positive/negative両方向でclosure。bare positive targetへの negative quantity addition(object/intransitiveもscope外)、negative length/count suru、unit conversionは残る。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1060: negative suru positive inverse'''
assert s.count(marker)==1
bullet='''- #1061: positive suru polarity+quantity simultaneous correction——`昨日2時間確認した`→`いや、3時間確認しなかった` を rewriteへ。suru quantity correction lifecycle双方向closure。bare positive target additionは残る ai-chat #1061/id975
'''
s=s.replace(marker,bullet+marker,1)
p.write_text(s)
print('docs1061 inserted')
