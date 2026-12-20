from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1080: generalized movement destination compound-index(子供を連れて計測館に行った)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1081: transfer recipient compound-index(母に手紙を送った)

- 問い: transfer eventがrecipientから辿れないwrite-ack lyingを解消できるか。
- 設計: transfer verb stem(送/あげ/渡/伝え/届け/貸/売/教え/見せ)前のに-recipient抽出。movement/meetingは発火しないlookahead限定。`母からもらった`は#1079で開通済み。
- 検証: game1081 fixture。event suite 1681 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、bench 4.7ms vs control 4.4ms、ai-chat #1081/id995
- 境界: meeting recipient `母に会った`、ながら/ずに chain、design-level各件は残る。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1080: generalized movement destination'''
assert s.count(marker)==1
bullet='''- #1081: transfer recipient compound-index——`母に手紙を送った`をrecipient keyへ。lookaheadをtransfer verb stemに限定 ai-chat #1081/id995
'''
s=s.replace(marker,bullet+marker,1)
old='recipient compound-index(`母に送った`——transfer-verb に adjunct、from-source は#1079で一部済み)、'
if old in s: s=s.replace(old,'',1)
else:
 import re
 s=re.sub(r'recipient compound-index\([^)]*\)(、|。)','',s,count=1)
p.write_text(s)
print('docs1081 inserted')
