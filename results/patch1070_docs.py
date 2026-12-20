from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1069: count after-particle movement reorder + count correction行き先照合bug修正
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1070: count removal correction(昨日3回走った→いや、走った)

- 問い: count removal(`いや、走った`)がtimeless junk duplicateを書くcorruptionを解消できるか。
- 発見: count additionは全frame既存開通。removalのみobject/movement/suru同型のjunk write corruption。
- 設計: duration quantity removal(#1053)と同じjustified broadening。`いや`下のbare restatementはcount撤回と解釈しtarget count=1 reset。surfaceは残りcount renderingがbare化。full-action count correction経路に input had_count False × target had_count True分岐を追加、topic/time/action/adjunct照合は既存流用(movement行き先照合は#1069)。
- pin flip(#1043 precedent): game1053/1054/1055/1057のcount_remove pinは旧corruption期待値だったため count=1 reset+no junkの新正解へ4件更新。
- 検証: game1070 fixture(deepcopy isolation)。event suite 1670 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU bench(warm): removal 3.9ms vs control 5.2ms、ai-chat #1070/id984
- 境界: negative count movement write(意味曖昧)、negative count correction、movement count correction lifecycle(surface再渲染)、intransitive/suru positive query quantity leniency再評価、pre-object/objectless counter ambiguity、object negative adjunct entailment scopeは残る。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1069: count after-particle movement reorder'''
assert s.count(marker)==1
bullet='''- #1070: count removal correction——`いや、走った`でcount=1 reset(bare broadening)。junk duplicate write corruption解消、game1053-57のpin4件を意図的flip ai-chat #1070/id984
'''
s=s.replace(marker,bullet+marker,1)
old='negative count movement write、count quantity addition/removal、movement count correction lifecycle(surface再渲染)、intransitive/suru positive query quantity leniency再評価、pre-object/objectless counter ambiguity、negative count correction、object negative adjunct entailment scope は残る'
if old in s:
 s=s.replace(old,'negative count movement write(意味曖昧でhonest reject妥当か)、movement count correction lifecycle(surface再渲染)、intransitive/suru positive query quantity leniency再評価、pre-object/objectless counter ambiguity、negative count correction、object negative adjunct entailment scope は残る',1)
p.write_text(s)
print('docs1070 inserted')
