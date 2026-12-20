from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1079: goal/source movement compound-index+`まで` fusion corruption修正
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1080: generalized movement destination compound-index(子供を連れて計測館に行った)

- 問い: transport movementがdestinationから辿れないwrite-ack lyingを解消できるか。
- 設計: surface終端`に|へ+movement`からdestination抽出。`を`存在時のみ——plain movementではdestination=primaryであり、compound分類のinversionを防ぐ構造的判別。
- root発見: 無条件抽出だとprimary/compound classificationがinvertし`topic_for_event`がcompanion bucketをprimary誤認——duration correction失敗としてcount suiteで検出。primary同定は構造的判別が必須。
- 誤抽出修正: transport te-form/quantity/chain boundary/purpose stemの4 guard。
- 検証: game1080 fixture。event suite 1680 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、ai-chat #1080/id994
- 境界: recipient、ながら/ずに chain、design-level各件は残る。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1079: goal/source movement compound-index'''
assert s.count(marker)==1
bullet='''- #1080: generalized movement destination——`子供を連れて計測館に行った`をdestination keyへ。primary/compound inversionによるtopic_for_event誤認を`を`判別で修正 ai-chat #1080/id994
'''
s=s.replace(marker,bullet+marker,1)
old='transport destination generalization(`子供を連れて計測館に行った`)、'
if old in s:
 s=s.replace(old,'',1)
p.write_text(s)
print('docs1080 inserted')
