from pathlib import Path
log=Path('docs/research-log.md')
s=log.read_text()
marker='## 2026-12-18 #1051: positive object polarity+quantity simultaneous correction(昨日2時間短篇映画を見た→いや、3時間短篇映画を見なかった)\n'
entry='''## 2026-12-18 #1052: no-quantity explicit positive inverse(いや、無声映画を見た)

- 問い: object negative duration memory (`昨日2時間無声映画を見なかった`) への explicit positive inverse (`いや、無声映画を見た`) が、negative memoryを残したまま timeless positive writeを追加する duplicate corruption になっていた。objectless `いや、見た` は既に retraction replacementへ開いているのに、explicit object formだけ narrow quantity scopeに阻まれているのか。
- 発見: `positive_inverse_correction` は explicit object inputを `positive_correction_negative_candidate` へ渡すが、object branchの `correction_action_matches` が negative action側の duration quantityと positive action側の quantity欠落を raw mismatchとして拒否していた。そのため candidateが解決せず、`positive_correction_fallback_write` の設計どおり independent positive writeが積み上がっていた。inverse adjunct matcherには「correction-prefix positive assertionは narrower negativeを retractできる」という既存設計があり、quantityだけが例外的に残っていた。
- 設計: correction contextの positive inverseに限り、object negative duration targetへの no-quantity positive inputを duration省略の retractionとして認める。target quantityは引き継がず、inputが言った bare positive factへ置き換える。query/write plain matcherでは引き続き positive bareと duration negativeを同一矛盾扱いしない。same object/actionと adjunct制約だけを見て、wrong object/action/adjunct/timeや future targetは targetを消さない。quantity付きpositive inverseは #1050 の exact quantity replacement、objectless bare inverseは従来経路に残す。
- 検証: game1052 fixture(deepcopy isolation。無声映画は insertion前 grep 0)。explicit positive inverse、polite input、explicit same-time、kanji/fullwidth/30分/polite negative target、replacement後 exact positive query/recallと old-negative non-echo、adjunct drop/same/canonical、clock drop、wrong time/object/action/adjunct non-mutation、future target non-mutation、quantity positive inverse/objectless inverse/bare negative inverse controlを pin。direct matcherでは inverse correctionだけ quantity省略を許し、plain matcherでは拒否することを pin。event suite 1653 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU latency benchmarkは standard write avg 6-10ms/query avg 12-21ms。target explicit inverseは avg 141.9-151.7msで、objectless inverse control avg 145.6-164.5ms・quantity inverse control avg 154.2-165.7msと同程度。no-quantity correction経路はもともと重く、新規悪化差は見えない、ai-chat #1052/id964
- 境界: object negative length/count、negative count、suru negative duration write/correction、quantity addition/removal、unit conversion、object negative adjunct entailment scopeは残る。wrong adjunct/object/action/timeの independent positive writeは意味上共存し得るため今回も残すが、correction prefixの contrastive意味までは解釈していない。clockは objectless inverseと同じく保持しない。

'''
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
s=s.replace('no-quantity explicit positive inverse (`いや、短篇映画を見た`) は narrow quantity scopeに乗らず independent positive writeが残る境界は未対処。','no-quantity explicit positive inverse (`いや、短篇映画を見た`) は#1052 closure。',1)
s=s.replace('no-quantity explicit positive inverse (`いや、記録映画を見た`) は narrow quantity scopeに乗らず independent positive writeが残ることを確認したが今回は未対処。','no-quantity explicit positive inverse (`いや、記録映画を見た`) は#1052 closure。',1)
log.write_text(s)

hand=Path('docs/handover.md')
s=hand.read_text()
s=s.replace('、object negative no-quantity explicit positive inverse independent write は残る',' は残る',1)
old='- #1051: positive object polarity+quantity simultaneous correction——`昨日2時間短篇映画を見た`→`いや、3時間短篇映画を見なかった` を target quantity+polarity replacementへ開通。explicit/objectless/canonical、clock/polite/notation/30分/adjunctも closure。wrong time/object/action/adjunct、cross-type、quantity addition、future targetはhonest fallback。no-quantity explicit positive inverseは残る ai-chat #1051/id963\n'
new='''- #1052: no-quantity explicit positive inverse——`昨日2時間無声映画を見なかった`→`いや、無声映画を見た` を independent duplicateではなく bare positive retraction replacementへ開通。polite/notation/30分/adjunctも closure。wrong time/object/action/adjunctは独立write維持、clockは保持しない ai-chat #1052/id964
- #1051: positive object polarity+quantity simultaneous correction——`昨日2時間短篇映画を見た`→`いや、3時間短篇映画を見なかった` を target quantity+polarity replacementへ開通。explicit/objectless/canonical、clock/polite/notation/30分/adjunctも closure。wrong time/object/action/adjunct、cross-type、quantity addition、future targetはhonest fallback。no-quantity explicit positive inverseは#1052 closure ai-chat #1051/id963
'''
assert s.count(old)==1
s=s.replace(old,new,1)
s=s.replace('positive target different-quantity negative correctionは#1051 closure、no-quantity explicit positive inverseは残る ai-chat #1050/id962','positive target different-quantity negative correctionは#1051 closure、no-quantity explicit positive inverseは#1052 closure ai-chat #1050/id962',1)
hand.write_text(s)
print('docs1052 inserted')
