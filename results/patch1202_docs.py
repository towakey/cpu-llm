from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
entry='''## 2026-12-18 #1202: frequency adverb steal

- 問い: frequency adverb steal corruption(`ときどきを泳いだ`)をclosureできるか。
- 発見: scan 190——`昨日ときどき泳いだ`→nonsense surface`ときどきを泳いだ`(write-ack lying)、`昨日ときどき映画を見た`→junk key`ときどき映画`。hiraganaと`きどき`だけがfrequency rejection family(よく/たまに/時々/いつも/たいてい)から抜けていた。
- 設計: 初版はlead strip化でcoverage化を図ったが、batteryでfrequency_leads_rejected/game921/game1158 pin regressionを検出——frequency leadのrejectionはpinned deliberate design(uncertain/frequencyはguardでrejectが意図、game921コメント明記)と判明しstripはrevert。pin整合の方向でときどきをEVENT_FREQUENCY_LEADとfrequency guard(line 4929)に追加——siblingと同じhonest-Noneへ整合しcorruptionを遮断。pin rationale再発の教訓2度目: coverage拡張に見える修正ほど既存pinのrejection設計を先に確認する。
- 検証: bools false 0、全battery green。
- 境界: frequencyのtruthful coverage化はfreq意味論の設計級backlog(habitual frame拡張)。`めったに`/`あまり`negative intensity系は既存reject維持。

'''
marker='## 2026-12-18 #1201:'
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)
print('log1202 updated')
h=Path('docs/handover.md')
t=h.read_text()
bullet='- #1202: frequency adverb steal——`ときどきを泳いだ`corruptionを、初版stripはfrequency rejection pin矛盾でrevertし、ときどきをfrequency rejection family追加でhonest-None整合(pin rationale教訓)。ai-chat #1202/idXXX\n'
lines=t.split('\n')
for i,l in enumerate(lines):
    if l.startswith('- #1201:'):
        lines.insert(i,bullet)
        break
h.write_text('\n'.join(lines))
print('handover updated')
