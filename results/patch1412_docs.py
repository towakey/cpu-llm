from pathlib import Path
log = Path("docs/research-log.md")
text = log.read_text()
entry = """## 2026-12-20 実験#1412: game1035 pin deliberate flip (count correction support)

battery186が検出した game1035_length_notation_quantity_ok regression の調査結果、
#1411の機構拡張は全て正しく、失敗はfixture内の1 static assertion のみだった:

`not srv.ACTION_QUANTITY_CORRECTION_FULL_RE.fullmatch("二十個")`

このpinはcount correction machinery非対応時代の設計で、#1411の strict same-unit
count-class gates導入により意図的に矛盾するようになった。probeで残り15 assertion
全てpass、correction/rewrite/state/query系の実動作boolは全てTrueと確認し、
pinを意図的flip(前例: game832 redo登録、game1308系)して設計根拠コメント付記。

negative resultなし——本件はbattery regression検出→root特定→deliberate pin flip
の正常な運用経路。memory記録のpin-check教訓の逆方向ケース: 機構拡張が旧pinを
positiveに反転させた場合はflipしてdocsに記録する。
"""
anchor = "## 2026-12-20"
idx = text.find(anchor)
text = text[:idx] + entry + "\n" + text[idx:]
log.write_text(text)

ho = Path("docs/handover.md")
htext = ho.read_text()
bullet = "- #1412: game1035 pin deliberate flip——battery186 regressionのrootは`二十個`non-match static assertion only。#1411 count machineryは全正解、旧pin(count未対応時代の設計)を意図的flip。\n"
lines = htext.splitlines(keepends=True)
for i, l in enumerate(lines):
    if l.startswith("- #1411:"):
        lines.insert(i, bullet)
        break
ho.write_text("".join(lines))
print("docs ok")
