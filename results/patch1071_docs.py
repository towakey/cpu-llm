from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1070: count removal correction(昨日3回走った→いや、走った)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1071: ni-drop topic-quantity fusion(昨日測時台2時間行った)

- 問い: `測時台2時間行った`(particle無し+quantity)のfake destination noun corruptionを解消できるか。
- 設計: #1067/#1069と同じmeaning-preserving reorder系。quantityをtopic前hoist+particle `に` restoreでcanonicalへ収束。
- 実装注意: greedy topicのdigit-splitting(`測時台25メートル`→topic `測時台2`+`5メートル`)を検出、topic末尾数字/漢数字を拒否するlookbehind guardで防止。
- 並行確認: negative count correction(polarity訂正)、negative target+positive count inverse、object negative adjunct entailmentは全frame既存開通——backlog項目のclosure確認。
- 検証: game1071 fixture(deepcopy isolation)。event suite 1671 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、ai-chat #1071/id985
- 境界: pre-object counter(counter compound `3本勝負`との真のambiguity)、negative count movement write(意味曖昧)、movement count correction lifecycle(surface再渲染)、intransitive/suru positive query quantity leniency再評価、design-level各件は残る。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1070: count removal correction'''
assert s.count(marker)==1
bullet='''- #1071: ni-drop topic-quantity fusion——`測時台2時間行った`のfake destination corruptionをreorder+particle restoreでcanonicalへ。digit-splitting guard。negative count correction/count inverse/object negative adjunct entailmentは既存開通を確認 ai-chat #1071/id985
'''
s=s.replace(marker,bullet+marker,1)
old='negative count movement write(意味曖昧でhonest reject妥当か)、movement count correction lifecycle(surface再渲染)、intransitive/suru positive query quantity leniency再評価、pre-object/objectless counter ambiguity、negative count correction、object negative adjunct entailment scope は残る'
if old in s:
 s=s.replace(old,'negative count movement write(意味曖昧でhonest reject妥当か)、movement count correction lifecycle(surface再渲染)、intransitive/suru positive query quantity leniency再評価、pre-object counter ambiguity(counter compound `3本勝負`との真のambiguity) は残る。negative count correction/count inverse/object negative adjunct entailmentは#1071でclosure確認済み',1)
p.write_text(s)
print('docs1071 inserted')
