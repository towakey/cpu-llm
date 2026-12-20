from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1053: intransitive positive quantity addition/removal(いや、2時間笑った / いや、笑った)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1054: object positive quantity addition/removal(いや、2時間見た / いや、見た)

- 問い: #1026残件だった object positive targetへの quantity addition/removalを開けられるか。bare object positive (`昨日長編映画を見た`) への correction (`いや、2時間長編映画を見た` / `いや、2時間見た`) は元memoryを残して timeless duplicateを作り、quantity object positive (`昨日長編映画を2時間見た`) への bare correction (`いや、長編映画を見た` / `いや、見た`) も duplicate/cross-topic writeになっていた。
- 発見: object full-action correctionは #1026で both sides quantity限定だった。objectless inputは topic `見` の独立writeになり、explicit object inputは同じobject topicへ timeless duplicateを足していた。object eventでは quantityが action slot (`parts[1]`) に入る一方、adjunct/clockは object prefixまたは `parts[0]` に残るため、#1053の intransitive constructorより既存 `quantity_corrected_object_event` の方が surface preservationに合う。
- 設計: correction contextの positive objectに限り、bare positiveへの quantity追加を target refinement、quantity positiveからの quantity省略を target broadeningとして扱う。objectless inputは discourse targetの object topicを引き継ぎ、explicit object inputは topic一致を要求する。same action/time/adjunctの single-date positive targetだけを replacementし、target time/object prefix/adjunct/clockを保つ。quantity familyは #1026と同じ replacement-supported object duration/length/counterに限定し、count、malformed numeral、wrong time/object/action/adjunct、future targetは開けない。both sides quantityの既存 replacementは変えない。
- 検証: game1054 fixture(deepcopy isolation。長編映画/梱包紐は insertion前 grep 0)。explicit/pre-object/canonical/objectless input、duration/length/counter addition/removal、polite input、explicit same-time、kanji/fullwidth/30分、adjunct drop/same/canonical、clock preservation、replacement後の bare/exact/cross-notation query/recallを pin。wrong time/object/action/adjunct、future target、count、malformedは non-mutation/fallbackを pin。event suite 1655 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU latency benchmarkは standard write avg 7-10ms/query avg 12-15ms。addition avg 35.8-36.5msで explicit addition control avg 34.7-35.7ms・既存replacement control avg 28.5-29.8msと同程度。bare removal avg 123.5-127.9msだが、bare-form wrong-time control 131.8ms・intransitive bare control 133.5msも同程度で、replacement自体より bare-form correction経路の既存コストが dominant、ai-chat #1054/id967
- 境界: movement/suru/count quantity addition/removal、unit conversion、negative count、object negative length/count、suru negative duration write/correction、object negative adjunct entailment scopeは残る。wrong action/object/timeの independent positive writeは意味上共存し得る既存contract。removal入力は #1053と同じく contrastiveなdetail correctionとして扱う。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
s=s.replace('negative count quantity、object/movement/suru/count quantity addition/removal、unit conversion、pre-object/objectless counter ambiguity、negative count correction、suru negative duration write/correction、object negative adjunct entailment scope は残る','negative count quantity、movement/suru/count quantity addition/removal、unit conversion、pre-object/objectless counter ambiguity、negative count correction、suru negative duration write/correction、object negative adjunct entailment scope は残る',1)
marker='''- #1053: intransitive positive quantity addition/removal——`昨日笑った`→`いや、2時間笑った` と `昨日2時間笑った`→`いや、笑った` を timeless duplicateではなく target refinement/broadening replacementへ開通。duration/length、polite/notation/30分/adjunct/clockも closure。object/movement/suru/count addition-removalは残る ai-chat #1053/id966
'''
assert s.count(marker)==1
bullet='''- #1054: object positive quantity addition/removal——`昨日長編映画を見た`→`いや、2時間見た` と `昨日長編映画を2時間見た`→`いや、見た` を timeless/cross-topic duplicateではなく target refinement/broadening replacementへ開通。explicit/objectless、duration/length/counter、polite/notation/30分/adjunct/clockも closure。movement/suru/count addition-removalは残る ai-chat #1054/id967
'''
s=s.replace(marker,bullet+marker.replace('object/movement/suru/count addition-removalは残る','#1054でobjectはclosure、movement/suru/count addition-removalは残る'),1)
p.write_text(s)
print('docs1054 inserted')
