from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1054: object positive quantity addition/removal(いや、2時間見た / いや、見た)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1055: movement positive quantity addition/removal(いや、2時間測光所に行った / いや、測光所に行った)

- 問い: #1054残件だった movement positive targetへの quantity addition/removalを開けられるか。bare movement positive (`昨日測光所に行った`) への correction (`いや、2時間測光所に行った`) は元memoryを残して timeless duplicateを作り、quantity movement positive (`昨日2時間測光所に行った`) への bare correction (`いや、測光所に行った`) も duplicateになっていた。
- 発見: movement positive correctionは #1038/#1041で both sides quantity限定だった。movement eventでは quantityが action prefixの先頭に置かれ、`movement_event_action_parts` の `parts[0]` に quantity+adjunctが混在するため、#1053と同じ `split_event_quantity_prefix` で quantity/adjunct/bare残留を分ければ objectより単純に addition/removalへ拡張できた。
- 設計: correction contextの positive movementに限り、bare positiveへの quantity追加を target refinement、quantity positiveからの quantity省略を target broadeningとして扱う。explicit movement input(に/へ particleまたは ni-drop)と destination topic一致を要求し、same action/time/adjunctの single-date positive targetだけを `quantity_corrected_movement_event` で replacementする。target time/adjunct/clockを保ち、quantity familyは duration/length(`ACTION_QUANTITY_CORRECTION_FULL_RE`)に限定する。count、malformed numeral、wrong time/destination/action/particle/adjunct、future targetは開けない。objectless input (`いや、2時間行った`/`いや、行った`) は movement frameを持たないため object #1054の objectless inheritanceとは非対称に independent writeのまま、canonical after-particle input (`測光所に2時間行った`) も movement frame外で残る。
- 検証: game1055 fixture(deepcopy isolation。測光所/灯台岬は insertion前 grep 0)。explicit/ni-drop/polite input、duration/length addition/removal、explicit same-time、kanji/fullwidth/30分、adjunct drop/same/wrong、clock preservation、replacement後の bare/exact/cross-notation query/recallを pin。wrong time/destination/action/particle、future target、count、malformedは non-mutation/fallbackを pin。event suite 1656 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU latency benchmarkは standard write avg 4.5ms/query avg 15.6ms。addition avg 36.7msで noncontrol avg 36.5msと同程度。removal avg 123.6msは既存 both-quantity replacement control avg 123.9msと同程度で、bare-form positive correction経路の既存コスト dominant、ai-chat #1055/id968
- 境界: suru/count quantity addition/removal、unit conversion、negative count、object negative length/count、suru negative duration write/correction、object negative adjunct entailment scopeは残る。objectless movement inputの target inheritance、canonical after-particle movement quantity inputは残る。wrong time/destination/action/particleの independent positive writeは意味上共存し得る既存contract。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
s=s.replace('negative count quantity、movement/suru/count quantity addition/removal、unit conversion','negative count quantity、suru/count quantity addition/removal、unit conversion',1)
marker='''- #1054: object positive quantity addition/removal——`昨日長編映画を見た`→`いや、2時間見た` と `昨日長編映画を2時間見た`→`いや、見た` を timeless/cross-topic duplicateではなく target refinement/broadening replacementへ開通。explicit/objectless、duration/length/counter、polite/notation/30分/adjunct/clockも closure。movement/suru/count addition-removalは残る ai-chat #1054/id967
'''
assert s.count(marker)==1
bullet='''- #1055: movement positive quantity addition/removal——`昨日測光所に行った`→`いや、2時間測光所に行った` と `昨日2時間測光所に行った`→`いや、測光所に行った` を timeless duplicateではなく target refinement/broadening replacementへ開通。explicit/ni-drop/polite、duration/length、notation/30分/adjunct/clockも closure。objectless input inheritance・canonical after-particle input・suru/count addition-removalは残る ai-chat #1055/id968
'''
s=s.replace(marker,bullet+marker.replace('movement/suru/count addition-removalは残る','#1055でmovementはclosure、suru/count addition-removalは残る'),1)
p.write_text(s)
print('docs1055 inserted')
