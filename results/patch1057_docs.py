from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1056: objectless suru/drop-wo duration quantity write corruption fix(昨日2時間確認した)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1057: suru quantity correction lifecycle(いや、2時間確認した / いや、確認した / いや、3時間確認した)

- 問い: #1056のwrite修正を土台に、suru quantity correction lifecycle(duration replacement、addition/removal)を開けられるか。#1036はlength both-quantity replacementだけで、duration replacementと addition/removalは independent writeのduplicateだった。
- 発見: suru correction branchは length-only both-quantity gateで、suru event shapeは movementと同じ `time+adjunct+quantity+topic+action` だったため、#1055と同じ constructorがそのまま再利用できた。objectless inputは suruでは topic自体が activity nounなので objectのような cross-topic inheritance問題がなく、設計が最も単純だった。
- 設計: object/movementと同じく、correction contextの positive suruに限り bare positiveへの quantity追加を target refinement、quantity positiveからの quantity省略を target broadening、both-quantityを replacementとして扱う。same topic/time/action/adjunctの single-date positive targetだけを replacementし、target time/adjunct/clockを保つ。quantity familyは duration/length(`ACTION_QUANTITY_CORRECTION_FULL_RE`)に限定し、count、malformed numeral、wrong time/action/adjunct、future targetは開けない。#1036のlength both-quantity replacementはこの一般形に absorbされる。
- 検証: game1057 fixture(deepcopy isolation。確認/練習は fixed stem lexicon nounで static grep 0にできない既存例外)。addition/removal/replacement、polite input、explicit same-time、kanji/fullwidth/30分、adjunct drop/same/wrong、clock preservation、length addition/removal/replacement、replacement後の bare/exact/cross-notation query/recallを pin。wrong time/action/adjunct、future target、count、malformedは non-mutation/fallbackを pin。event suite 1658 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU bench(warm)は addition avg 35.8msで noncontrol avg 38.0msと同程度、removal avg 123.1ms・replacement avg 123.6msは movement/objectと同じ positive correction target-scanの既存コスト帯、ai-chat #1057/id970
- 境界: これで positive quantity correction lifecycleは intransitive/object/movement/suru全frameで closure。count quantity addition/removal、negative duration suru write/correction、unit conversion、negative count、object negative length/count、objectless やった/編んだ quantity write、object negative adjunct entailment scopeは残る。wrong time/action/adjunctの independent positive writeは意味上共存し得る既存contract。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
s=s.replace('negative count quantity、suru correction lifecycle/count quantity addition/removal、unit conversion','negative count quantity、count quantity addition/removal、unit conversion',1)
marker='''- #1056: objectless suru/drop-wo duration write corruption修正'''
assert s.count(marker)==1
bullet='''- #1057: suru quantity correction lifecycle——`昨日確認した`→`いや、2時間確認した` addition、`昨日2時間確認した`→`いや、確認した` removal、`いや、3時間確認した` duration replacementを開通。#1036 length replacementを吸収し positive quantity correctionは intransitive/object/movement/suru全frame closure。count addition-removal、negative duration suru、objectless やった/編んだ quantity writeは残る ai-chat #1057/id970
'''
s=s.replace(marker,bullet+marker,1)
p.write_text(s)
print('docs1057 inserted')
