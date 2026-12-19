from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
entry='''## 2026-12-19 #1213: ku-adverb steal batch

- 問い: 未登録く-adverbのsteal corruption(`楽しく泳いだ`)をclosureできるか。
- 発見: scan 228——`楽しく泳いだ`→junk key`楽しく`+nonsense surface`楽しくを泳いだ`、`楽しく映画を見た`→fused junk key`楽しく映画`、`1日中泳いだ`→`1日中を泳いだ`、`一瞬泳いだ`→`一瞬を泳いだ`。早く/速く/強く等はquantity core登録済みでtruthful coverageのprecedent。negative側は`強く泳がなかった`→`強くを泳がなかった`等登録済みadverbでもcorruption(manner scope拒否pin`manner_adverb_negative_rejected`の網漏れ)。`1日中`はkanji`一日中`がpinned stripなのにdigit variantのみcorruptionの非対称。
- 設計: (a)quantity core lexicon拡張——感情/様態く-adverb batch22件+一瞬を追加しpositive/future/movement/object全frameでverbatim truthful coverage化(object frameはcanonical reorder`映画を楽しく見た`に無償乗せ)。(b)digit`1日中`をstrip alternationにparity追加。(c)negative側はNEGATIVE_UNSUPPORTED_MODIFIER_REにmanner adverb batch追加——`楽しく泳がなかった`≠`泳がなかった`のscope semanticsでdegree modifierと同設計のuniform honest-None化——corruptionも同時closure。causal-te(`寒くて泳がなかった`)はmodifier probeのte-stripで保護され無影響。(d)suru frameのmanner-adverb steal(`強く確認した`→`強くを確認した`)はdrop-wo guardにquantity-core lexicon topic条件追加でdiscard——suru reparseが無償所有し`早く確認した`/`少し確認した`のhonest-Noneもcoverage化。
- 検証: 初版batteryでte-causal pin regression 2件を検出——quantity reorderが`忙しくて`のく-adverbをてから分離mangle(`て映画を忙しく見た`)する潜伏衝突で、quantity末尾く+rest先頭て guard追加で修正後 bools false 0(環境artifact除く)、全battery green。
- 境界: open classのく-adverb全件はlexicon限界——未登録語はpositiveでもcorruption残留(段階的追加運用)。negative manner coverage化はscope metadata設計級。

'''
marker='## 2026-12-19 #1212:'
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)
print('log1213 updated')
h=Path('docs/handover.md')
t=h.read_text()
bullet='- #1213: ku-adverb steal batch——`楽しく泳いだ`nonsense surface/`楽しく映画`fusion corruptionをquantity lexicon拡張でcoverage化、negative側はmanner scope設計でuniform honest-None化。ai-chat #1213/idXXX\n'
marker2='- #1212:'
assert t.count(marker2)==1
t=t.replace(marker2,bullet+marker2,1)
h.write_text(t)
print('handover1213 updated')
