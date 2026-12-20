from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1064: positive-target polarity+quantity addition(昨日確認した→いや、3時間確認しなかった)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1065: negative write pipeline cost根因修正——regex cache thrash(542ms→50.7ms)

- 問い: #1058 backlogの negative write pipeline cost(bare negative suru write 543ms)の根因は何か。
- 発見: surrogate scanそのものではなく python regex compile cache thrash。parse/match pipelineはtopicやaction surfaceをpatternに埋め込むため1回のnegative write pathで約1200種類のpatternをcompileするが、python default cacheは512 entryで全writeがthrashしていた。profileではwall timeの87%がre.compile内部(20 writeで23220 compile call)。
- 設計: `re._MAXCACHE = 4096` をmodule import時に設定(6行)。working set約1200にheadroom、evictionはLRU。動作変更なし。
- 効果(server経路、warm avg): bare negative suru write 542.0→50.7ms、companion negative write 499.1→8.2ms、negative suru correction 132.5→14.1ms、negative addition 251.6→25.2ms、negative exact query 168.8→11.3ms。#1059-#1064で「negative pipeline costと同根」と記録したcorrection costも全解消。test batteryのwall timeも大幅短縮。
- 検証: 性能only fixのためfixture追加なし、全battery無退行: event suite 1665 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、ai-chat #1065/id979
- 教訓: small architectureのparse costはalgorithmではなくcache localityで決まる。bare write残り50msはpositive pipeline全fail後にnegative chainへ入る構造costだが実用十分。objectless negative input inheritance、negative length/count suru write、unit conversion、count quantity addition/removalは残る。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1064: positive-target polarity+quantity addition'''
assert s.count(marker)==1
bullet='''- #1065: negative write pipeline cost根因修正——regex cache thrash(`re._MAXCACHE=4096`)。negative write 542→50.7ms、correction 132→14ms、query 168→11ms。negative pipeline costのbacklogは解消 ai-chat #1065/id979
'''
s=s.replace(marker,bullet+marker,1)
# backlog line update: remove negative write pipeline cost
old_backlog='negative write pipeline cost(bare negative suru avg 543ms)、'
if old_backlog in s:
 s=s.replace(old_backlog,'',1)
p.write_text(s)
print('docs1065 inserted')
