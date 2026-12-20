from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1055: movement positive quantity addition/removal(いや、2時間測光所に行った / いや、測光所に行った)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1056: objectless suru/drop-wo duration quantity write corruption fix(昨日2時間確認した)

- 問い: suru correction調査の前提として、`昨日2時間確認した` の objectless suru duration writeが truthfully開通しているか。
- 発見: corruptionだった。drop-wo frameの clock groupが `2時間` の先頭 `2時` を時刻として部分captureし、残り `間` を object化して `昨日2時間を確認した` という nonsense memoryを topic `間` に ack裏で書いていた(write-ack lying)。`3時間半` は quantity `3時間`+topic `半`、`30分` は topic `3`+quantity_late `0分` の digit split、漢数字/fullwidthでも同じクラス。さらに object wo-drop input `昨日2時間映画見た` も clock stealで topic `間映画` へ corruptしていた。clock pattern `時(?!間)` の lookaheadは EVENT_CLOCK_TIME_RE に既存だったが drop-wo frameにはなかった。
- 設計: (1) drop-wo clock groupに `時(?!間)` lookaheadを追加するだけでは quantity fragment化した dual-suru steal(topic `確認`+action `確認した` の overlap split不能による backtrack corruption)が残るため、(2) count-first dual-suru guardを拡張し、quantity+topic+quantity_lateの結合が duration quantityだけで構成される場合は action問わず drop-wo candidateを破棄する。real objectが quantity fragmentだけで構成されることはないため安全で、suru noun(`確認`/`予約`/`練習`/`注文` 等)はsuru frameが正しくreparseし、non-suru objectless(`2時間編んだ`/`2時間やった`)はcorruptionではなくhonest fallbackになる。
- 検証: game1056 fixture(deepcopy isolation。確認/予約/練習/注文/映画は fixed stem lexicon nounで static grep 0にできない既存例外、#1036と同じクラス)。duration全notation(ASCII/kanji/fullwidth/時間半/30分)write、exact/cross-notation/bare query/recall、polite、half/minutes digit-split guard、pseudo-topic非生成、non-suru honest fallback、object wo-drop repair(`昨日2時間映画見た`→`昨日映画を2時間見た`)、clock/length/count non-regressionを pin。event suite 1657 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU bench(warm)は write avg 4.0-5.4ms、bare query avg 12-13ms。exact quantity queryは avg 63ms(variance大)でintransitive/object control(13-16ms)より高いが、このtruthful query surface自体が今回新設でcorruption時代のbaselineは存在せずCPU実用範囲、ai-chat #1056/id969
- 境界: suru durationの correction lifecycle(both-quantity replacement、addition/removal)は未開通で `いや、3時間確認した` は truthful independent write(duplicate)のまま。negative duration suru write/correction、objectless やった/編んだ の quantity write、unit conversion、negative countは残る。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
s=s.replace('negative count quantity、suru/count quantity addition/removal、unit conversion','negative count quantity、suru correction lifecycle/count quantity addition/removal、unit conversion',1)
marker='''- #1055: movement positive quantity addition/removal——`昨日測光所に行った`→`いや、2時間測光所に行った` と `昨日2時間測光所に行った`→`いや、測光所に行った` を timeless duplicateではなく target refinement/broadening replacementへ開通。explicit/ni-drop/polite、duration/length、notation/30分/adjunct/clockも closure。objectless input inheritance・canonical after-particle input・suru/count addition-removalは残る ai-chat #1055/id968
'''
assert s.count(marker)==1
bullet='''- #1056: objectless suru/drop-wo duration write corruption修正——`昨日2時間確認した` の clock steal(`2時`+topic `間`)と quantity fragment stealを root fix。duration全notation/dual stem全般/object wo-drop `2時間映画見た` も開通。suru correction lifecycle、negative duration suru、objectless やった/編んだ quantity writeは残る ai-chat #1056/id969
'''
s=s.replace(marker,bullet+marker,1)
p.write_text(s)
print('docs1056 inserted')
