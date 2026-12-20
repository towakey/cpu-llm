from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1057: suru quantity correction lifecycle(いや、2時間確認した / いや、確認した / いや、3時間確認した)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1058: negative duration suru write exact scope(昨日2時間確認しなかった)

- 問い: backlogだった negative duration suru writeを、#1046 intransitive/#1049 objectと同じ narrow exact scopeで開けられるか。`昨日2時間確認しなかった` は honest fallbackだった。
- 発見: blockerは2段だった。(1) negative suru frameが全quantityを blanket rejectしていた、(2) `NEGATIVE_UNSUPPORTED_MODIFIER_RE` gateが durationを含む negative inputを捕まえて movement/intransitive/objectだけを試し hard-Noneに落としていた(suruは gate chainに無かった)。bare negative suruの query scope semantics自体は object/intransitive negative durationと同じ narrow exact scopeに乗ることが probeで確認できた。
- 設計: strict duration(`TIME_DURATION_QUANTITY_FULL_RE`)だけを受け、length/counter/count/malformed numeralは honest fallback維持。surfaceは positive canonicalと同じ quantity前置。modifier gate chainへ `parse_negative_suru_write` を最後尾に追加し、parts extractionへ `suru_event_action_parts` を追加する最小差分。exact negative queryと same-quantity positive query(contradiction evidence)と recallは echo、bare positive/bare negative/different-quantity queryは scope外。#1049の suru rejection pinと `numeric_quantity_negative_rejected` の suru caseは意図的coverage更新(count object/movement rejection pinは維持)。
- 検証: game1058 fixture(deepcopy isolation。確認/練習は fixed stem lexicon nounで static grep 0にできない既存例外)。ASCII/kanji/fullwidth write、cross-notation exact query echo、30分/時間半、polite write/cross-register echo、clock/timeless/adjunct preservation、non-dual stem(練習)、length/count/counter/malformed non-writeを pin。event suite 1659 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU bench(warm)は negative duration suru write avg 6.3ms、exact query avg 14.2ms(object negative control 11.4msと同程度)、ai-chat #1058/id971(typo訂正 id972)
- 発見(副次): bare negative suru write(`昨日確認しなかった`)は pre-existingで avg 543msの高コスト。変更前HEADでも parse-level 140msで、negative pipelineの深い surrogate scanが原因。quantity negativeは modifier gate short-circuitで速い。negative write pipeline costは別backlog。
- 境界: negative suru quantity correction(`いや、3時間確認しなかった`)、polarity inverse、negative length/count suru、unit conversion、object negative length/countは残る。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
s=s.replace('negative count quantity、count quantity addition/removal、unit conversion','negative count quantity、count quantity addition/removal、negative write pipeline cost(bare negative suru avg 543ms)、unit conversion',1)
marker='''- #1057: suru quantity correction lifecycle'''
assert s.count(marker)==1
bullet='''- #1058: negative duration suru write exact scope——`昨日2時間確認しかった` 系ではなく `昨日2時間確認しなかった` を narrow exact scopeで開通。notation/polite/clock/timeless/adjunct closure、length/count/counter/malformedは fallback維持。negative suru correction/polarity inverseは残る ai-chat #1058/id971(訂正id972)
'''
s=s.replace(marker,bullet+marker,1)
p.write_text(s)
print('docs1058 inserted')
