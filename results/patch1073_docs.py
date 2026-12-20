from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1072: count query metadata truth照合(inverted truthfulness修正)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1073: postposed wo-drop suru quantity reorder(昨日確認3回した)

- 問い: `確認3回した`(wo-drop suru+postposed quantity)のwrite corruptionを解消できるか。
- 発見: write-ack lying scanで3件のcorruption候補を発見。本件はdigit-split object化(`確認3を回した`)または fake topic fusion(`確認2時間`)でrecall全否定。
- 設計: meaning-preserving reorder系第4弾。quantityをsuru noun前hoistでcanonical `3回確認した`へ。#1071と同じdigit-split guard。negative countはcanonical honest rejectへ収束。
- scan残り2件はbacklog: purpose-form movementのdestination compound-index欠落(`映画を見に計測館に行った`が`計測館の経験は？`否定)、intransitive たり-form fake topic(`泳いだり`)。
- 検証: game1073 fixture(deepcopy isolation)。event suite 1673 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、ai-chat #1073/id987
- 境界: scan残り2件、count lifecycle根本、pre-object counter ambiguity、negative count movement write、leniency再評価、design-level各件は残る。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1072: count query metadata truth照合'''
assert s.count(marker)==1
bullet='''- #1073: postposed wo-drop suru quantity reorder——`確認3回した`のdigit-split/fake topic corruptionをcanonicalへ。scanでpurpose-form movement destination compound-index欠落とintransitive たり-form corruptionをbacklog発見 ai-chat #1073/id987
'''
s=s.replace(marker,bullet+marker,1)
old='negative count movement write(意味曖昧でhonest reject妥当か)、count lifecycle根本(surface化石count rewrite設計——#1072で実害解消済み)、intransitive/suru positive query quantity leniency再評価、pre-object counter ambiguity(counter compound `3本勝負`との真のambiguity) は残る'
if old in s:
 s=s.replace(old,'purpose-form movement destination compound-index欠落(`映画を見に計測館に行った`→`計測館の経験は？`否定)、intransitive たり-form fake topic corruption(`泳いだりした`)、negative count movement write(意味曖昧でhonest reject妥当か)、count lifecycle根本(surface化石count rewrite設計——#1072で実害解消済み)、intransitive/suru positive query quantity leniency再評価、pre-object counter ambiguity は残る',1)
p.write_text(s)
print('docs1073 inserted')
