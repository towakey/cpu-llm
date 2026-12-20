from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1052: no-quantity explicit positive inverse(いや、無声映画を見た)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1053: intransitive positive quantity addition/removal(いや、2時間笑った / いや、笑った)

- 問い: #1023残件だった input quantityなし/target quantityなしの positive intransitive correctionを開けられるか。bare positive (`昨日笑った`) への full quantity correction (`いや、2時間笑った`) は元memoryを残したまま timeless `2時間笑った` を追加し、quantity positive (`昨日2時間笑った`) への bare correction (`いや、笑った`) も元memoryと timeless `笑った` が残る duplicate corruption になっていた。
- 発見: positive full-action correctionは both sides quantityを要求し、addition/removalを設計上除外していた。`母と2時間` のような quantity付きprefixは既存 splitterで adjunct+quantityへ分解できるが、`母と`/`10時に` だけのprefixは actionなしなので particle終端でも bare residual扱いだった。そのため addition/removalで target adjunct/clockを保つ道がなかった。
- 設計: correction contextの positive intransitiveに限り、bare positiveへの duration/length quantity追加を target refinement、quantity positiveからの quantity省略を target broadeningとして扱う。same topic/action/time/adjunctの single-date positive targetだけを replacementし、target time/adjunct/clockを保って input action surfaceを使う。prefix専用splitterでは particle終端residualを adjunctとみなす。count quantity、malformed numeral、wrong time/action/adjunct、future target、object/movement/suruは開けない。both sides quantityの既存 replacementは変えない。
- 検証: game1053 fixture(deepcopy isolation。笑いは insertion前 grep 0。泳ぎは length-natural な fixed-stem exception)。duration/length addition/removal、polite input、explicit same-time、kanji/fullwidth/30分、adjunct drop/same、clock preservation、replacement後の bare/exact/cross-notation query/recallを pin。wrong time/action/adjunct、future target、count、malformedは non-mutation/fallbackを pin。event suite 1654 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU latency benchmarkは standard write avg 8-9ms/query avg 15-24ms。target addition avg 42.3-44.1ms、removal avg 33.1-40.2msで、既存 quantity replacement control avg 35.8-37.8msと同程度、ai-chat #1053/id966
- 境界: object/movement/suru/count quantity addition/removal、unit conversion、negative count、object negative length/count、suru negative duration write/correction、object negative adjunct entailment scopeは残る。removal入力 (`いや、笑った`) は polarity denialでも読めるが、positive targetへの `いや` 付き入力なので contrastiveなdetail correctionとして扱う。count target/inputは occurrence-count専用設計へ残し、今回は replacementしない。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
s=s.replace('negative count quantity、quantity addition/removal、unit conversion、pre-object/objectless counter ambiguity、negative count correction、suru negative duration write/correction、object negative adjunct entailment scope は残る','negative count quantity、object/movement/suru/count quantity addition/removal、unit conversion、pre-object/objectless counter ambiguity、negative count correction、suru negative duration write/correction、object negative adjunct entailment scope は残る',1)
marker='''- #1052: no-quantity explicit positive inverse——`昨日2時間無声映画を見なかった`→`いや、無声映画を見た` を independent duplicateではなく bare positive retraction replacementへ開通。polite/notation/30分/adjunctも closure。wrong time/object/action/adjunctは独立write維持、clockは保持しない ai-chat #1052/id964
'''
assert s.count(marker)==1
bullet='''- #1053: intransitive positive quantity addition/removal——`昨日笑った`→`いや、2時間笑った` と `昨日2時間笑った`→`いや、笑った` を timeless duplicateではなく target refinement/broadening replacementへ開通。duration/length、polite/notation/30分/adjunct/clockも closure。object/movement/suru/count addition-removalは残る ai-chat #1053/id966
'''
s=s.replace(marker,bullet+marker,1)
p.write_text(s)
print('docs1053 inserted')
