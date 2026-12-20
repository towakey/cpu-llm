from pathlib import Path
log = Path("docs/research-log.md")
text = log.read_text()
entry = """## 2026-12-20 実験#1416/#1417: counter registration batch + eval boundary fusion closure

#1416: scan 909で発見——`2セット泳いだ`→`昨日2セットを泳いだ` nonsense inversion
(unreachable key+garbled surface write-ack lying)。`2丁`が正解だった事実からcount-unit
登録pathのcomposeを確認し、master quantity coreにスポーツ/活動unit(セット/ラウンド/
周回/ゲーム)追加。`2時間強`のapproximant強も弱と同じquantity-anchored classでstrip追加。
周 bare除外(週間backtrack risk)、レーン/ターン/ピースは人為的入力でmarginal residual。

#1417: scan 910で発見——eval adjective boundary fusion 2系統:
1. かった-family compound eval(気持ちよかった/すごかった等)がEVAL_ADJ_LEXICON未登録で
   短いsuffix(よかった)にsplitし`散歩気持ち` junk key化——lexicon登録でclosure
2. だった-family —— `大変だった`はcopula_state frameが先にcaptureし、`の仕事大変`を
   topic化する経路だった。na-eval re-split機構(最高|最悪|微妙|静か|綺麗|きれい|無事)は
   既存だが大変が欠落——1語追加でclosure。settraceでreturn line特定しframe ordering
   (copula_state 6382 < topic_eval 6475)を解明

調査教訓: 同形input(微妙vs大変)の片方のみ正解なら、正解側を通る特殊経路(re-split list)
の存在を疑う——frame本体の問題ではなくlist membership問題と切り分けられる。
"""
anchor = "## 2026-12-20"
idx = text.find(anchor)
text = text[:idx] + entry + "\n" + text[idx:]
log.write_text(text)

ho = Path("docs/handover.md")
htext = ho.read_text()
bullet = "- #1416: counter registration batch(セット/ラウンド/周回/ゲーム)+強 approximant strip——`2セット泳いだ`inversion nonsense closure。\n- #1417: eval boundary fusion closure——かった-family compound eval lexicon登録+copula_state na-eval re-splitに大変追加。\n"
lines = htext.splitlines(keepends=True)
for i, l in enumerate(lines):
    if l.startswith("- #1414:"):
        lines.insert(i, bullet)
        break
ho.write_text("".join(lines))
print("docs ok")
