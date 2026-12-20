from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1068: duration/length unit-equivalent quantity scope key(1時間=60分、1m=100cm)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1069: count after-particle movement reorder + count correction行き先照合bug修正

- 問い: `測時台に3回行った`(count after-particle)のwrite corruptionを解消できるか。
- 設計: #1067のreorderをcount(`N回`)へ拡張。数詞必須なので`毎回`/`今回`をeatしない。negative count writeはcanonical path自体がhonest rejectのためcoverage外(lyingなし)。
- 副次発見: game1028pin競合の調査でpre-existing lying-class bugを露出。count correction `いや、5回観察小屋に行った`が計測館memoryを書き換えるcorruption。full-action count correction経路でmovement inputの行き先(fc_topic)が未照合で、wrong_destination pinはafter-particle入力の偶然parse失敗でpassしていただけだった。root fix: input_kind==movementでfc_topic==topic必須化。objectless leniency維持。
- 検証: game1069 fixture(deepcopy isolation)。event suite 1669 bool false 0(game1028も真のrejectionでpass)、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、ai-chat #1069/id983
- 境界: negative count movement write、count quantity addition/removal、movement count correction lifecycle(surface再渲染)、intransitive/suru positive query quantity leniency再評価、pre-object/objectless counter ambiguity、object negative adjunct entailment scopeは残る。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1068: duration/length unit-equivalent scope key'''
assert s.count(marker)==1
bullet='''- #1069: count after-particle movement reorder＋count correction行き先照合bug修正——`測時台に3回行った`開通。`いや、5回観察小屋に行った`が計測館memoryを書き換えるpre-existing corruptionを root fix ai-chat #1069/id983
'''
s=s.replace(marker,bullet+marker,1)
old='negative count quantity、count quantity addition/removal、count after-particle movement、intransitive/suru positive query quantity leniency再評価、pre-object/objectless counter ambiguity、negative count correction、object negative adjunct entailment scope は残る'
if old in s:
 s=s.replace(old,'negative count movement write、count quantity addition/removal、movement count correction lifecycle(surface再渲染)、intransitive/suru positive query quantity leniency再評価、pre-object/objectless counter ambiguity、negative count correction、object negative adjunct entailment scope は残る',1)
p.write_text(s)
print('docs1069 inserted')
