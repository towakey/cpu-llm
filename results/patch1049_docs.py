from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='## 2026-12-18 #1048: positive intransitive polarity+quantity simultaneous correction(昨日2時間困った→いや、3時間困らなかった)\n'
entry='''## 2026-12-18 #1049: object negative duration exact scope(昨日2時間立体映画を見なかった)

- 問い: positive object quantity (`昨日映画を2時間見た`) は既に開通しているのに、negative counterpart (`昨日2時間映画を見なかった`) が write fallbackのままなのは何故か。movement/intransitive duration negativeと同じく、bare/different quantityへ意味を広げない narrow exact scopeとして開通できるか。
- 発見: `parse_negative_object_event_write` は lead/actionどちらの quantityも一律rejectし、unsupported modifier gateの duration例外も movement/intransitiveだけを見ていた。writeを開けた後も、object eventでは quantityが action slot (`parts[1]`) に入るのに negative quantity scopeが prefix slotだけを見ていたため、kanji/fullwidth cross-matchが外れていた。positive query側の contradiction matchingも quantity表記をraw比較していた。
- 設計: object negative writeでは wellformed duration quantityだけを受け、object-first canonicalへ揃える。count/length/malformed numeral/future/attributive `2時間の`/duplicate quantity/wo-drop/objectless suruは開けない。unsupported modifier gateでは object action slotからも duration quantityを取り、wellformed durationだけ例外通過する。negative/positive queryの quantity scopeは prefix/action両slotを見て notation keyで比較し、exact action比較の直前だけ numeric notationを正規化する。unit conversionはしない。
- 検証: game1049 fixture(deepcopy isolation。立体映画は insertion前 grep 0)。leading/canonical write、exact leading/canonical query、recall、kanji/fullwidth cross-notation、30分、polite cross-register、companion adjunct 3位置、topic `は`、positive same-quantity contradictionを pin。bare negative/positiveとdifferent quantityの non-overanswer、count/malformed/future/attributive/duplicate/wo-drop/suru non-write、negative duration correction/bare correction/positive target different-quantity simultaneous correctionの non-mutation fallbackも pin。positive target same-quantity negative correctionとpositive-positive quantity correctionは既存closure維持。event suite 1650 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU latency benchmarkはwrite avg 7-10ms/query avg 25-79ms(host noiseあり)。targetはcold worst-case write avg 47.9-54.0ms/query avg 152.4-192.6msで、positive quantity control(write 46.8ms/query 183.9ms)と同程度、plain negative controlはwrite 7.2ms/query 45.1ms、ai-chat #1049/id961
- 境界: object negative duration correction (`いや、3時間映画を見なかった` / `いや、3時間だけ`)、positive targetへの different-quantity simultaneous correction、wo-drop negative、suru negative duration write/correction、object negative length/count、unit conversion、quantity addition/removal、timeless negative writeは残る。`30分`/`0.5時間`の単位換算はしない。`母と`付き object negative memoryが adjunct省略queryへechoする既存object adjunct leniencyは変更していない; negativeではentailment方向が逆なので truthfulness検討候補として残す。

'''
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
old='negative count correction、object/suru negative duration write/correction は残る'
new='negative count correction、object negative duration correction、suru negative duration write/correction、object negative adjunct entailment scope は残る'
assert s.count(old)==1
s=s.replace(old,new,1)
marker='- #1048: positive intransitive polarity+quantity simultaneous correction——'
bullet='- #1049: object negative duration exact scope——`昨日2時間立体映画を見なかった` を object-first canonical exact negative memoryへ開通。leading/canonical/polite/30分/cross-notation/topic`は`/companion adjunct位置違いとsame-quantity positive contradictionも closure。bare/different quantityはhonest fallback。count/malformed/future/attributive/duplicate/wo-drop/suruとnegative duration correctionは残る ai-chat #1049/id961\n'
assert s.count(marker)==1
s=s.replace(marker,bullet+marker,1)
p.write_text(s)
print('docs patched')
