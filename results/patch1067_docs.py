from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1066: objectless negative input inheritance(昨日映画を見なかった→いや、3時間見なかった)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1067: after-particle movement quantity reorder(昨日測時台に2時間行った)

- 問い: `昨日測時台に2時間行った` が verb stem `行き`の下にverbatim indexされ canonical query/recall全てがmemoryを否定する write-ack lying corruptionを解消できるか。
- 設計: rejectではなく meaning-preserving reorderによるcoverage化。duration/length quantityは自由にfloatするためtopic前hoistは意味保存。`reorder_after_particle_movement_quantity`を `normalize_event_text`の時間strip後に適用(write/query/correction/negative surrogate全てが通る)。topic charsetはcompanion/particle文字を除外し `母と`/clock `10時に`をeatしない。count(`3回`)は別subsystem意味論で除外。副次効果: `車に2時間乗った`もwrite可能に。negative/futureも同時開通。
- 実装注意: 最初impl先頭でreorderしたらgreedy topicが時間語`昨日`をeatするcorruptionが発生、時間strip後に移して解消。
- 検証: game1067 fixture(deepcopy isolation。測時台は確立済みfixture noun)。event suite 1667 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU bench(warm): after-particle write avg 5.1ms vs pre-particle control 5.0ms、cost差なし、ai-chat #1067/id981
- 境界: count after-particle、count quantity addition/removal、negative count quantity/correction、unit conversion、object negative adjunct entailment scopeは残る。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1066: objectless negative input inheritance'''
assert s.count(marker)==1
bullet='''- #1067: after-particle movement quantity reorder——`測時台に2時間行った`のwrite corruptionをmeaning-preserving reorderでcoverage化。negative/future/車に乗ったも開通 ai-chat #1067/id981
'''
s=s.replace(marker,bullet+marker,1)
# stale backlog cleanup
old='negative count quantity、count quantity addition/removal、unit conversion、pre-object/objectless counter ambiguity、negative count correction、suru negative duration write/correction、object negative adjunct entailment scope は残る'
if old in s:
 s=s.replace(old,'negative count quantity、count quantity addition/removal、count after-particle movement、unit conversion、pre-object/objectless counter ambiguity、negative count correction、object negative adjunct entailment scope は残る',1)
p.write_text(s)
print('docs1067 inserted')
