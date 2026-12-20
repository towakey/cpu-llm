from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1086: chain第二clause adjunct-prefix strip(映画を見て母に手紙を送った)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1087: bare delete-shape routing修正(最後のは嘘)

- 問い: bare `最後のは嘘`の撤回が機能しているか。
- 発見: pre-existing lying-class corruption——correction pipelineに入らずfact-write化し、撤回対象は生存+garbage fact `最後の=嘘`保存の二重corruption。ackは返るのに削除されない。
- 設計: is_correctionにdelete shape群追加、not-prefix branchで直接処理、is_fact_write gateでfallthrough pollution防止の3点。
- 検証: game1087 fixture。event suite 1687 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、ai-chat #1087/id1001
- 境界: chain cancellation coverage(honest-None)は残る。fact-write fallbackはis_correction gate全体の設計緊張——他のcorrection shapeにも同種holeが潜在する可能性。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1086: chain第二clause adjunct-prefix strip'''
assert s.count(marker)==1
bullet='''- #1087: bare delete-shape routing——`最後のは嘘`がfact-write化するlying-class corruptionを3点修正 ai-chat #1087/id1001
'''
s=s.replace(marker,bullet+marker,1)
p.write_text(s)
print('docs1087 inserted')
