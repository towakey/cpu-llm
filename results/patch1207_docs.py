from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
entry='''## 2026-12-19 #1207: concessive/cause adjunct fusion guard

- 問い: concessive/cause adjunct fusion clusterをclosureできるか。
- 発見: scan 207-208——`雨にもかかわらず泳いだ`→`かかわらずを雨に泳いだ` nonsense surface、`雨のため泳いだ`→`雨のためを泳いだ` object insertion、`疲れて泳がなかった`→junk key`疲れて泳` stem fusion、`泳ぐより走った`→`泳ぐよりを走った` comparative insertion。全てwrite-ack lying class。
- 設計: input guardでhonest-None化——truthful parse不能な形状のみ対象。(a)`にも(かか|関)わらず`、(b)bare`のため`(に/の/は後続除外で#1194ために path保護)、(c)dictionary-form+より+verb comparative。positive adjunct verbatim surface(`疲れて泳いだ`/`雨で泳がなかった`)はtruthfulのため対象外。初版regex 2件bug(かかわらず音写/empty alternationでlookahead無効化)をprobe検出し修正。**negative cause adjunctは別経緯**: 初版は入力guardでhonest-None化したが、batteryがte-causal pin regression 5件を検出——`疲れて寝なかった`/`忙しくて見なかった`はpinned全対応frame(line 827 EVENT_CAUSAL_TE_SURFACE)であり入力guardは設計矛盾。guardをrevertし真のrootを調査すると、corruptionはexistence-negative frame(`Xがなかった`)がぐ-godan negative stem(`泳が`)を`泳`+がと誤食するcollisionと判明——既存guardのadjunct charset`[とで]`がて/に adjunctを未カバーだったため`疲れて泳`/`一緒に泳`/`必死に泳`がstealされていた。charsetを`[とでてに]`に拡張し`泳ぎ`key正索引化——`昨日卵がなかった`/`昨日水泳がなかった`のexistence parseは無退行。pin lesson再確認: rejection系guard追加前に該当frameのpinned support範囲をgrep確認。
- 検証: bools false 0(環境artifact除く)、全battery green。
- 境界: concessiveのtruthful coverage化(両clause索引)は複文split設計級。`雨のせいで`/`代わりに`はverbatim correct確認済み。`騒ぐ`等未登録verbのcausal negativeはhonest-None維持。

'''
marker='## 2026-12-19 #1206:'
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)
print('log1207 updated')
h=Path('docs/handover.md')
t=h.read_text()
bullet='- #1207: concessive/cause adjunct fusion guard——`かかわらずを雨に泳いだ`/`雨のためを泳いだ`/`泳ぐよりを走った` corruption clusterをinput guard honest-None化+`疲れて泳` stem fusionをexistence guard charset拡張でroot fix(te-causal pin regression検出によるrevert→root調査の経緯)。ai-chat #1207/idXXX\n'
marker2='- #1206:'
assert t.count(marker2)==1
t=t.replace(marker2,bullet+marker2,1)
h.write_text(t)
print('handover1207 updated')
