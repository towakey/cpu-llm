from pathlib import Path

log = Path('docs/research-log.md')
text = log.read_text()
entry = '''## 2026-12-17 #1013: wo-drop/fused transport negative(子供連れて行かなかった/連れて行ってこなかった)

- 問い: #1011/#1012 で explicit を-marked transport は開いたが、日常 register の wo-drop/fused `子供連れて行かなかった`/`子供連れて行ってこなかった` が honest-None のまま残る問題を閉じられるか
- 発見: negative drop-wo parser は surrogate 方式で汎用だった。欠けていたのは transport positive forms の drop-wo lexicon 登録だけで、`連れて行かなかった` は正規 godan、`連れて行ってこなかった`/`連れてこなかった` は final 来る の irregular negative derivation が必要だった。simple positive `連れてきた` は既存 positive te-ki collapse contract で core `連れた` に畳まれる。lexicon 追加だけでは #592 の `猫病院連れて行った` fusion が正しい action segmentation で復活し、旧 te-ending guard を bypass する regression になることも probe で確認した
- 設計: drop-wo lexicon に base `連れた/連れました`、transport `連れて行った/行きました`、simple/round-trip te-come positive forms を追加。negative derivation では stem-final `てき` を `てこなかった` へ irregular 変換し、unsupported `きなかった` を生成しない。`猫病院` のような病院-ending topic は wo-drop transport では destination-fusion として reject し、explicit `猫病院を連れて行った` assertion は従来どおり受け取る。negative scope は exact に保ち、`連れて行ってこなかった` から base `連れて行かなかった`/`連れなかった` へは reduction しない
- 検証: game1013 fixture(養子/弟子/老人/病人/子猫/子犬/幼猫/老猫/後輩/娘/仔猫——insertion 前 grep 0)。wo-drop casual/polite positive/negative write が canonical を-marked memory へ乗り、exact/timeless/cross-register query へ echo。round-trip positive は base positive query への stronger-memory entailment echo、round-trip/simple negative の base query は honest fallback。wrong time は fallback。bare positive correction、round-trip negative inverse correction、simple te-come negative→positive correction(core `連れた` collapse)を index state で pin。#592 `猫病院連れて行った` positive/negative reject も pin
- 検証: event suite 1614 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 7ms/query avg 15ms
- 境界: `持って行く/持ってくる` transport variants、未来 wo-drop transport plan(`明日双子連れて行ってくる`)、`連れて来た` 表記揺れは residual。transportable-object animacy は病院-ending destination fusion の closed guardのみで、一般 semantic classification は導入していない

'''
marker = '## 2026-12-17 #1012: compound round-trip transport coverage と particleless nominal cancellation\n'
assert text.count(marker) == 1
text = text.replace(marker, entry + marker, 1)
log.write_text(text)

hand = Path('docs/handover.md')
text = hand.read_text()
old = '- backlog: wo-drop/fused transport negative(`子供連れて行かなかった`/`子供連れて行ってこなかった`)と `持って` transport variants は残る。`映画ばかり見た` の topic 融合も同種 marginal。activity noun/object-purpose ambiguity の closed guard 外 residual と potential past(`見れた`/`泳げた`)honest-None coverage は残る\n'
new = '- backlog: `持って` transport variants と未来 wo-drop transport plan(`明日双子連れて行ってくる`)、`連れて来た` 表記揺れは残る。`映画ばかり見た` の topic 融合も同種 marginal。activity noun/object-purpose ambiguity の closed guard 外 residual と potential past(`見れた`/`泳げた`)honest-None coverage は残る\n'
assert text.count(old) == 1
text = text.replace(old, new, 1)
old = '- #1012: compound round-trip transport coverage pin——explicit `連れて行ってきた/こなかった` は既存開通を fixture 化。particleless nominal cancellation(`XをVるのやめた`)の stale plan/write-ack lying を closure ai-chat #1012/id924\n'
new = '- #1013: wo-drop/fused transport——`子供連れて行った/行かなかった/行ってきた/行ってこなかった` 開通。irregular te-come negative derivation と `猫病院` fusion guard も closure\n' + old
assert text.count(old) == 1
text = text.replace(old, new, 1)
hand.write_text(text)
print('docs patched')
