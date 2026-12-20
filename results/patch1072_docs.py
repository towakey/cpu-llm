from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1071: ni-drop topic-quantity fusion(昨日測時台2時間行った)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1072: count query metadata truth照合(inverted truthfulness修正)

- 問い: count correction後に真のcountを名指しするobject exact queryがdenialされる逆転を解消できるか。
- 発見: count correctionはmetadata countをretuneするがsurfaceのinfix化石countは残る。object frameのstrict count照合が化石のみを見ていたため、真のcount queryがdenial、化石count queryがechoする inverted truthfulness。
- 設計: count×count照合でmetadata truth count一致でもpass。uncorrectedはmetadata==化石で不変、wrong countはstrict維持、化石queryは真値render echo(leniency整合)。
- 検証: game1072 fixture(deepcopy isolation)。event suite 1672 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、ai-chat #1072/id986
- 境界: count lifecycle根本(surface化石countのrewrite設計——実害は解消)、pre-object counter ambiguity、negative count movement write、intransitive/suru positive query quantity leniency再評価、design-level各件は残る。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1071: ni-drop topic-quantity fusion'''
assert s.count(marker)==1
bullet='''- #1072: count query metadata truth照合——訂正後の真count exact queryがdenialされるobject frame inverted truthfulnessを修正。metadata count照合追加 ai-chat #1072/id986
'''
s=s.replace(marker,bullet+marker,1)
old='negative count movement write(意味曖昧でhonest reject妥当か)、movement count correction lifecycle(surface再渲染)、intransitive/suru positive query quantity leniency再評価、pre-object counter ambiguity(counter compound `3本勝負`との真のambiguity) は残る'
if old in s:
 s=s.replace(old,'negative count movement write(意味曖昧でhonest reject妥当か)、count lifecycle根本(surface化石count rewrite設計——#1072で実害解消済み)、intransitive/suru positive query quantity leniency再評価、pre-object counter ambiguity(counter compound `3本勝負`との真のambiguity) は残る',1)
p.write_text(s)
print('docs1072 inserted')
